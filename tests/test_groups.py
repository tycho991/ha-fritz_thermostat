"""Tests for the handling of Fritzbox thermostat groups."""

from __future__ import annotations

from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets import async_remove_config_entry_device
from custom_components.fritzbox_thermostat_presets.api import FritzConnectionError
from custom_components.fritzbox_thermostat_presets.const import DOMAIN

from .conftest import GROUP, GROUP_UID, THERMOSTAT, UID


def thermostat_device(device_registry: dr.DeviceRegistry, entry: MockConfigEntry) -> dr.DeviceEntry:
    return next(
        device
        for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id)
        if (DOMAIN, "12345 0000001") in device.identifiers
    )


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_group_gets_no_device_or_entities(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    await setup_integration(hass, config_entry)

    devices = dr.async_entries_for_config_entry(device_registry, config_entry.entry_id)
    assert [device.identifiers for device in devices] == [{(DOMAIN, "12345 0000001")}]
    unique_ids = {
        entry.unique_id for entry in er.async_entries_for_config_entry(entity_registry, config_entry.entry_id)
    }
    assert unique_ids
    assert all(unique_id.startswith(UID) for unique_id in unique_ids)
    # The schedule coordinator only asks for the thermostat
    assert {call.args[0] for call in mock_api.get_unit_config.await_args_list} == {UID}


async def test_group_names_are_kept_on_outage(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    presets = config_entry.runtime_data.presets
    assert presets.groups == {GROUP_UID: "Ground floor"}

    mock_api.get_units.side_effect = FritzConnectionError("temporary outage")
    await presets.async_refresh()

    assert presets.groups == {GROUP_UID: "Ground floor"}
    assert UID in presets.data


# --- Device cleanup --------------------------------------------------------------------------


async def test_removes_device_of_reported_group(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    entity_registry: er.EntityRegistry,
) -> None:
    """An older version created a device with entities for the group."""
    config_entry.add_to_hass(hass)
    group_device = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, GROUP_UID)}, name="Ground floor"
    )
    group_entity = entity_registry.async_get_or_create(
        "number", DOMAIN, f"{GROUP_UID}_comfort_temperature", config_entry=config_entry, device_id=group_device.id
    )

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert device_registry.async_get(group_device.id) is None
    assert entity_registry.async_get(group_entity.entity_id) is None
    thermostat = thermostat_device(device_registry, config_entry)
    assert er.async_entries_for_device(entity_registry, thermostat.id)


async def test_remove_device_only_if_not_reported(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, device_registry: dr.DeviceRegistry
) -> None:
    await setup_integration(hass, config_entry)
    thermostat = thermostat_device(device_registry, config_entry)
    gone = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, "12345 0000009")}, name="Deleted thermostat"
    )
    # A group deleted on the Fritzbox is no longer reported either
    deleted_group = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, "grp000000-0000099")}, name="Old group"
    )

    assert not await async_remove_config_entry_device(hass, config_entry, thermostat)
    assert await async_remove_config_entry_device(hass, config_entry, gone)
    assert await async_remove_config_entry_device(hass, config_entry, deleted_group)


async def test_removes_device_of_group_with_other_ain(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """The API does not promise that AIN and UID of a group are equal; older versions used the AIN."""
    mock_api.get_units.side_effect = lambda: [THERMOSTAT, {**GROUP, "ain": "grp000000"}]
    config_entry.add_to_hass(hass)
    group_device = device_registry.async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, "grp000000")}, name="Ground floor"
    )

    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert device_registry.async_get(group_device.id) is None
    assert thermostat_device(device_registry, config_entry)
