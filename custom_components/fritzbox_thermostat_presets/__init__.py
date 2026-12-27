"""Thermostat Presets for Fritzbox: comfort and eco temperature of FRITZ!DECT thermostats."""

from __future__ import annotations

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME, Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .api import FritzSmartHomeApi
from .const import DOMAIN, LOGGER
from .coordinator import (
    DeviceCoordinator,
    RuntimeData,
    ScheduleCoordinator,
    ThermostatPresetsConfigEntry,
    ThermostatPresetsCoordinator,
    device_ains,
    holiday_store,
    schedule_store,
)
from .frontend import async_register_frontend
from .holiday_services import async_setup_holiday_services
from .services import async_setup_services

PLATFORMS = [Platform.BINARY_SENSOR, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    async_setup_services(hass)
    async_setup_holiday_services(hass)
    await async_register_frontend(hass)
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
    _async_remove_group_devices(hass, entry, presets)

    # Timer data is optional for comfort/eco: a failure here must not block the setup
    schedule = ScheduleCoordinator(hass, entry, presets)
    await schedule.async_load_remembered()
    loaded = set(presets.data)
    await schedule.async_refresh()
    # A coordinator only polls while it has listeners; no entity uses the timer data yet
    entry.async_on_unload(schedule.async_add_listener(lambda: None))

    devices = DeviceCoordinator(hass, entry, presets)
    entry.runtime_data = RuntimeData(presets=presets, schedule=schedule, devices=devices)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    # The devices exist only now; every poll of the box writes model and firmware to them
    entry.async_on_unload(devices.async_add_listener(devices.async_update_device_registry))
    await devices.async_refresh()

    async def load_details() -> None:
        await schedule.async_refresh()
        await devices.async_refresh()

    @callback
    def load_new_thermostats() -> None:
        """Do not leave the schedule and model of a new thermostat empty until the next regular poll."""
        loaded.intersection_update(presets.data)
        if new := presets.data.keys() - loaded:
            loaded.update(new)
            entry.async_create_task(hass, load_details(), "load new thermostats")

    load_new_thermostats()
    entry.async_on_unload(presets.async_add_listener(load_new_thermostats))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ThermostatPresetsConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: ThermostatPresetsConfigEntry) -> None:
    """Delete the remembered schedules and holiday data of the entry."""
    await schedule_store(hass, entry.entry_id).async_remove()
    await holiday_store(hass, entry.entry_id).async_remove()


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, device: dr.DeviceEntry
) -> bool:
    """Allow deleting a device only if the Fritzbox no longer reports it as a thermostat."""
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None:  # not loaded: what the box reports is unknown
        return False
    ains = {unit.get("ain", uid) for uid, unit in (runtime.presets.data or {}).items()}
    return not device_ains(device) & ains


@callback
def _async_remove_group_devices(
    hass: HomeAssistant, entry: ThermostatPresetsConfigEntry, presets: ThermostatPresetsCoordinator
) -> None:
    """Remove devices that older versions created for Fritzbox groups the box still reports."""
    dev_reg = dr.async_get(hass)
    thermostats = {unit.get("ain", uid) for uid, unit in presets.data.items()}
    for device in dr.async_entries_for_config_entry(dev_reg, entry.entry_id):
        ains = device_ains(device)
        if ains & presets.group_ids and not ains & thermostats:
            LOGGER.info("Removing device %s: Fritzbox groups are no devices any more", device.name)
            # Home Assistant deletes the device and its entities once no config entry uses it
            dev_reg.async_update_device(device.id, remove_config_entry_id=entry.entry_id)
