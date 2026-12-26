"""Polls the Fritzbox for thermostat data."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    FritzAuthError,
    FritzConnectionError,
    FritzError,
    FritzSmartHomeApi,
    device_details,
    group_identifiers,
    groups_from_units,
    thermostats_from_units,
)
from .const import (
    DOMAIN,
    LOGGER,
    MAX_AGE_PRESETS,
    MAX_AGE_SCHEDULE,
    SCHEDULE_UPDATE_INTERVAL,
    TEMPERATURE_STEP,
    UPDATE_INTERVAL,
)
from .holiday import Period, ended, reconcile, round_temperature, to_fritz, without
from .schedule import valid_weekly

type ThermostatPresetsConfigEntry = ConfigEntry[RuntimeData]

STORE_VERSION = 1


def schedule_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, dict[str, Any]]]:
    """Storage of the last valid weekly timer per thermostat UID of one config entry."""
    return Store(hass, STORE_VERSION, f"{DOMAIN}.{entry_id}")


def holiday_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, dict[str, Any]]]:
    """Storage of the year of each holiday period and the last holiday temperature per thermostat UID."""
    return Store(hass, STORE_VERSION, f"{DOMAIN}.{entry_id}.holidays")


def holiday_config(config: dict[str, Any] | None) -> dict[str, Any]:
    """``holidayPeriods`` of a unit configuration."""
    thermostat = ((config or {}).get("interfaces") or {}).get("thermostatInterface") or {}
    return thermostat.get("holidayPeriods") or {}


def box_holiday_temperature(config: dict[str, Any] | None) -> float | None:
    """Holiday temperature stored on the FRITZ!Box; None without periods (the box drops it then)."""
    temperature = holiday_config(config).get("temperature") or {}
    if temperature.get("mode") != "temperature" or temperature.get("celsius") is None:
        return None
    return float(temperature["celsius"])


class ThermostatPresetsCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Holds the thermostat units keyed by UID."""

    def __init__(self, hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, api: FritzSmartHomeApi) -> None:
        super().__init__(hass, LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.api = api
        # Names of the Fritzbox groups keyed by UID; groups get no devices of their own
        self.groups: dict[str, str] = {}
        # UIDs and AINs of the groups, to recognize their devices of older versions
        self.group_ids: set[str] = set()
        # Time of the last successful poll, and whether an outage within the limit is being logged
        self._last_success: datetime | None = None
        self._outage_logged = False

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            units = await self.api.get_units()
        except FritzAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FritzConnectionError as err:
            if self.data and self._last_success and dt_util.utcnow() - self._last_success <= MAX_AGE_PRESETS:
                log = LOGGER.debug if self._outage_logged else LOGGER.warning
                log(
                    "FRITZ!Box not reachable; keeping the last thermostat data for up to %d minutes: %s",
                    MAX_AGE_PRESETS.total_seconds() // 60,
                    err,
                )
                self._outage_logged = True
                return self.data
            # Too old to show: the entities become unavailable; the coordinator logs the outage itself
            self._outage_logged = False
            raise UpdateFailed(str(err)) from err
        except FritzError as err:
            raise UpdateFailed(str(err)) from err
        if self._outage_logged:
            LOGGER.info("FRITZ!Box reachable again")
            self._outage_logged = False
        self._last_success = dt_util.utcnow()
        self.groups = groups_from_units(units)
        self.group_ids = group_identifiers(units)
        return thermostats_from_units(units)


class ScheduleCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Holds the unit configuration (incl. weekly timer) of every thermostat, keyed by UID."""

    def __init__(
        self, hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, presets: ThermostatPresetsCoordinator
    ) -> None:
        super().__init__(
            hass, LOGGER, config_entry=entry, name=f"{DOMAIN}_schedule", update_interval=SCHEDULE_UPDATE_INTERVAL
        )
        self.presets = presets
        self._store = schedule_store(hass, entry.entry_id)
        # {uid: {"weekly": [...], "updated": <ISO time>}}
        self.remembered: dict[str, dict[str, Any]] = {}
        self._holiday_store = holiday_store(hass, entry.entry_id)
        # {uid: {"periods": [Period.as_store()], "temperature": float | None}}
        self.holidays: dict[str, dict[str, Any]] = {}
        # Holiday periods of the box with the assigned year, keyed by UID
        self.periods: dict[str, list[Period]] = {}
        # Serializes read-modify-write of holiday periods (actions, number, cleanup)
        self.holiday_lock = asyncio.Lock()
        # Serializes read-modify-write of the weekly timers (action set_schedule, schedule switch)
        self.timer_lock = asyncio.Lock()
        self._cleanup_failed: set[str] = set()
        # Time of the last successful read per thermostat, and the thermostats of a logged outage
        self._last_read: dict[str, datetime] = {}
        self._unreadable: set[str] = set()

    async def async_load_remembered(self) -> None:
        """Load the remembered schedules and holiday data; call before the first refresh."""
        self.remembered = await self._store.async_load() or {}
        self.holidays = await self._holiday_store.async_load() or {}

    def remembered_weekly(self, uid: str) -> list[dict[str, Any]] | None:
        """Last valid weekly timer list read from the FRITZ!Box for a thermostat."""
        return valid_weekly((self.remembered.get(uid) or {}).get("weekly"))

    async def _async_remember(self, data: dict[str, dict[str, Any]]) -> None:
        # Independent of timerMode: a list kept while the timer is disabled is a valid schedule too
        changed = False
        for uid, config in data.items():
            weekly = valid_weekly((config.get("timer") or {}).get("weekly"))
            if weekly is None or (self.remembered.get(uid) or {}).get("weekly") == weekly:
                continue
            self.remembered[uid] = {"weekly": weekly, "updated": dt_util.utcnow().isoformat()}
            changed = True
        if changed:
            await self._store.async_save(self.remembered)

    # --- Holiday periods -------------------------------------------------------------------

    def known_periods(self, uid: str) -> list[Period]:
        """Remembered holiday periods of a thermostat with their year."""
        periods = []
        for data in (self.holidays.get(uid) or {}).get("periods") or []:
            try:
                periods.append(Period.from_store(data))
            except (KeyError, TypeError, ValueError):
                continue
        return periods

    def remembered_temperature(self, uid: str) -> float | None:
        """Last holiday temperature known for a thermostat (the box drops it without periods)."""
        temperature = (self.holidays.get(uid) or {}).get("temperature")
        # Older versions could remember values between the steps, which the box does not accept
        return round_temperature(float(temperature), TEMPERATURE_STEP) if temperature is not None else None

    def holiday_temperature(self, uid: str) -> float | None:
        """Holiday temperature of the box, else the last known one."""
        temperature = box_holiday_temperature((self.data or {}).get(uid))
        return temperature if temperature is not None else self.remembered_temperature(uid)

    def periods_from_config(self, uid: str, config: dict[str, Any]) -> list[Period]:
        """Holiday periods of a unit configuration with the remembered or assigned year."""
        box_periods = holiday_config(config).get("periods") or []
        return reconcile(box_periods, self.known_periods(uid), dt_util.now(), dt_util.get_default_time_zone())

    async def async_remember_holidays(
        self, uid: str, periods: list[Period] | None = None, temperature: float | None = None
    ) -> None:
        """Remember the periods (with year) and/or the holiday temperature of a thermostat."""
        entry = dict(self.holidays.get(uid) or {})
        if periods is not None:
            entry["periods"] = [period.as_store() for period in sorted(periods, key=lambda period: period.start)]
            self.periods[uid] = sorted(periods, key=lambda period: period.start)
        if temperature is not None:
            entry["temperature"] = temperature
        if entry != self.holidays.get(uid):
            self.holidays[uid] = entry
            await self._holiday_store.async_save(self.holidays)

    async def _async_reconcile(self, uid: str, config: dict[str, Any]) -> list[Period]:
        periods = self.periods_from_config(uid, config)
        await self.async_remember_holidays(uid, periods, box_holiday_temperature(config))
        return periods

    async def _async_delete_ended(self, uid: str, config: dict[str, Any]) -> dict[str, Any]:
        """Delete ended periods from the box so they do not apply again next year."""
        periods = await self._async_reconcile(uid, config)
        finished = ended(periods, dt_util.now())
        if not finished:
            return config
        name = (self.presets.data or {}).get(uid, {}).get("name", uid)
        try:
            await self.presets.api.set_holiday_periods(uid, to_fritz(without(periods, finished)))
            config = await self.presets.api.get_unit_config(uid)
        except FritzError as err:
            log = LOGGER.debug if uid in self._cleanup_failed else LOGGER.warning
            log("Could not delete ended holiday periods of %s; retrying with the next update: %s", name, err)
            self._cleanup_failed.add(uid)
            return config
        self._cleanup_failed.discard(uid)
        LOGGER.info(
            "Deleted ended holiday periods of %s: %s",
            name,
            ", ".join(f"{period.start.isoformat()} – {period.end.isoformat()}" for period in finished),
        )
        await self._async_reconcile(uid, config)
        return config

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        data: dict[str, dict[str, Any]] = {}
        errors: list[str] = []
        # Holds while reading: a holiday action must not change the periods between read and cleanup
        async with self.holiday_lock:
            # Only now: a poll that ran while this one waited has stored newer data
            previous = self.data or {}
            # One after another: the FRITZ!Box is no big server
            for uid in self.presets.data or {}:
                try:
                    config = await self.presets.api.get_unit_config(uid)
                except FritzError as err:
                    # Login problems are handled by the presets coordinator (reauth)
                    errors.append(f"{uid}: {err}")
                    self._keep_or_drop(uid, previous, data, err)
                    continue
                if uid in self._unreadable:
                    self._unreadable.discard(uid)
                    LOGGER.info("The timer of %s can be read again", self._name(uid))
                self._last_read[uid] = dt_util.utcnow()
                # Only fresh data is cleaned up: never write based on an old configuration
                data[uid] = await self._async_delete_ended(uid, config)
            if errors and not data:
                raise UpdateFailed("; ".join(errors))
            # Still locked: the next poll must find this data as soon as it gets the lock
            await self._async_remember(data)
        return data

    def _name(self, uid: str) -> str:
        return (self.presets.data or {}).get(uid, {}).get("name", uid)

    def _keep_or_drop(
        self, uid: str, previous: dict[str, dict[str, Any]], data: dict[str, dict[str, Any]], err: FritzError
    ) -> None:
        """Keep the last data of a thermostat that cannot be read until it is MAX_AGE_SCHEDULE old."""
        last = self._last_read.get(uid)
        if uid in previous and last is not None and dt_util.utcnow() - last <= MAX_AGE_SCHEDULE:
            log = LOGGER.debug if uid in self._unreadable else LOGGER.warning
            log(
                "Could not load the timer of %s; keeping the last one for up to %d minutes: %s",
                self._name(uid),
                MAX_AGE_SCHEDULE.total_seconds() // 60,
                err,
            )
            self._unreadable.add(uid)
            data[uid] = previous[uid]
            return
        # Too old to show: the thermostat is left out and its schedule entities become unavailable
        if uid not in self._unreadable:
            LOGGER.warning("Could not load the timer of %s: %s", self._name(uid), err)
            self._unreadable.add(uid)


def device_ains(device: dr.DeviceEntry) -> set[str]:
    """AINs of the thermostats of this integration in a device.

    Devices of other integrations can have identifiers with any number of parts.
    """
    return {identifier[1] for identifier in device.identifiers if len(identifier) == 2 and identifier[0] == DOMAIN}


class DeviceCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Devices of overview/devices keyed by device UID: manufacturer, model and firmware of the thermostats.

    Only the device page shows them, so they are read every 10 minutes independent of the schedules and
    the writing actions, and an error keeps the last values without a warning.
    """

    def __init__(
        self, hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, presets: ThermostatPresetsCoordinator
    ) -> None:
        super().__init__(
            hass, LOGGER, config_entry=entry, name=f"{DOMAIN}_devices", update_interval=SCHEDULE_UPDATE_INTERVAL
        )
        self.presets = presets

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            devices = await self.presets.api.get_devices()
        except FritzError as err:
            LOGGER.debug("Could not load the devices of the FRITZ!Box: %s", err)
            return self.data or {}
        return {device["UID"]: device for device in devices if isinstance(device, dict) and "UID" in device}

    @callback
    def async_update_device_registry(self) -> None:
        """Write manufacturer, model and firmware of the thermostats to their devices if they changed.

        The manufacturer is the one the box reports; "AVM" only while none is known for the device.
        Devices the entities have not created yet are left out; call again after the platforms are set up.
        """
        dev_reg = dr.async_get(self.hass)
        # Identifiers are only unique within a config entry
        entries = {
            ain: entry
            for entry in dr.async_entries_for_config_entry(dev_reg, self.config_entry.entry_id)
            for ain in device_ains(entry)
        }
        for uid, unit in (self.presets.data or {}).items():
            entry = entries.get(unit.get("ain", uid))
            if entry is None:
                continue
            device = (self.data or {}).get(unit.get("deviceUid") or unit.get("ain", uid))
            details = device_details(device) if device else {}
            if "manufacturer" not in details and not entry.manufacturer:
                details["manufacturer"] = "AVM"
            if any(getattr(entry, key) != value for key, value in details.items()):
                dev_reg.async_update_device(entry.id, **details)


@dataclass
class RuntimeData:
    """Coordinators of one config entry."""

    presets: ThermostatPresetsCoordinator
    schedule: ScheduleCoordinator
    devices: DeviceCoordinator
