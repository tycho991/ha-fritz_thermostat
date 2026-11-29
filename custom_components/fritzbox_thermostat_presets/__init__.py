"""Thermostat Presets for Fritzbox: comfort and eco temperature of FRITZ!DECT thermostats."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import FritzSmartHomeApi
from .const import DOMAIN
from .coordinator import (
    RuntimeData,
    ScheduleCoordinator,
    ThermostatPresetsConfigEntry,
    ThermostatPresetsCoordinator,
    schedule_store,
)
from .services import async_setup_services

PLATFORMS = [Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ThermostatPresetsConfigEntry) -> bool:
    api = FritzSmartHomeApi(
        async_get_clientsession(hass),
        entry.data[CONF_HOST],
        entry.data[CONF_USERNAME],
        entry.data[CONF_PASSWORD],
    )
    presets = ThermostatPresetsCoordinator(hass, entry, api)
    await presets.async_config_entry_first_refresh()

    # Timer data is optional for comfort/eco: a failure here must not block the setup
    schedule = ScheduleCoordinator(hass, entry, presets)
    await schedule.async_load_remembered()
    await schedule.async_refresh()
    # A coordinator only polls while it has listeners; no entity uses the timer data yet
    entry.async_on_unload(schedule.async_add_listener(lambda: None))

    entry.runtime_data = RuntimeData(presets=presets, schedule=schedule)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ThermostatPresetsConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ThermostatPresetsConfigEntry) -> None:
    """Delete the remembered schedules of the entry."""
    await schedule_store(hass, entry.entry_id).async_remove()
