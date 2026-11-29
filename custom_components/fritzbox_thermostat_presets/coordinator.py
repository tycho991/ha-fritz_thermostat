"""Polls the Fritzbox for thermostat data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    FritzAuthError,
    FritzConnectionError,
    FritzError,
    FritzSmartHomeApi,
    groups_from_units,
    thermostats_from_units,
)
from .const import DOMAIN, LOGGER, SCHEDULE_UPDATE_INTERVAL, UPDATE_INTERVAL
from .schedule import valid_weekly

type ThermostatPresetsConfigEntry = ConfigEntry[RuntimeData]

STORE_VERSION = 1


def schedule_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, dict[str, Any]]]:
    """Storage of the last valid weekly timer per thermostat UID of one config entry."""
    return Store(hass, STORE_VERSION, f"{DOMAIN}.{entry_id}")


class ThermostatPresetsCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Holds the thermostat units keyed by UID."""

    def __init__(self, hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, api: FritzSmartHomeApi) -> None:
        super().__init__(hass, LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.api = api
        # Names of the Fritzbox groups keyed by UID; groups get no devices of their own
        self.groups: dict[str, str] = {}

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            units = await self.api.get_units()
        except FritzAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FritzConnectionError as err:
            if self.data:
                LOGGER.warning("FRITZ!Box temporarily unavailable; keeping last successful thermostat data: %s", err)
                return self.data
            raise UpdateFailed(str(err)) from err
        except FritzError as err:
            raise UpdateFailed(str(err)) from err
        self.groups = groups_from_units(units)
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

    async def async_load_remembered(self) -> None:
        """Load the remembered schedules; call before the first refresh."""
        self.remembered = await self._store.async_load() or {}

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

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        previous = self.data or {}
        data: dict[str, dict[str, Any]] = {}
        errors: list[str] = []
        # One after another: the FRITZ!Box is no big server
        for uid in self.presets.data or {}:
            try:
                data[uid] = await self.presets.api.get_unit_config(uid)
            except FritzError as err:
                # Login problems are handled by the presets coordinator (reauth)
                errors.append(f"{uid}: {err}")
                if uid in previous:
                    LOGGER.warning("Could not load the timer of %s; keeping the last one: %s", uid, err)
                    data[uid] = previous[uid]
        if errors and not data:
            raise UpdateFailed("; ".join(errors))
        await self._async_remember(data)
        return data


@dataclass
class RuntimeData:
    """Coordinators of one config entry."""

    presets: ThermostatPresetsCoordinator
    schedule: ScheduleCoordinator
