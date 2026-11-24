"""Polls the Fritzbox for thermostat data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import FritzAuthError, FritzConnectionError, FritzError, FritzSmartHomeApi
from .const import DOMAIN, LOGGER, SCHEDULE_UPDATE_INTERVAL, UPDATE_INTERVAL

type ThermostatPresetsConfigEntry = ConfigEntry[RuntimeData]


class ThermostatPresetsCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Holds the thermostat units keyed by UID."""

    def __init__(self, hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, api: FritzSmartHomeApi) -> None:
        super().__init__(hass, LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL)
        self.api = api

    async def _async_update_data(self) -> dict[str, dict[str, Any]]:
        try:
            return await self.api.get_thermostats()
        except FritzAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except FritzConnectionError as err:
            if self.data:
                LOGGER.warning("FRITZ!Box temporarily unavailable; keeping last successful thermostat data: %s", err)
                return self.data
            raise UpdateFailed(str(err)) from err
        except FritzError as err:
            raise UpdateFailed(str(err)) from err


class ScheduleCoordinator(DataUpdateCoordinator[dict[str, dict[str, Any]]]):
    """Holds the unit configuration (incl. weekly timer) of every thermostat, keyed by UID."""

    def __init__(
        self, hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, presets: ThermostatPresetsCoordinator
    ) -> None:
        super().__init__(
            hass, LOGGER, config_entry=entry, name=f"{DOMAIN}_schedule", update_interval=SCHEDULE_UPDATE_INTERVAL
        )
        self.presets = presets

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
        return data


@dataclass
class RuntimeData:
    """Coordinators of one config entry."""

    presets: ThermostatPresetsCoordinator
    schedule: ScheduleCoordinator
