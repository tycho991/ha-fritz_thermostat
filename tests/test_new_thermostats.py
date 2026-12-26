"""Tests for thermostats the Fritzbox reports only after the setup."""

from __future__ import annotations

import copy
from typing import Any
from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.const import DOMAIN

from .conftest import DEVICE, THERMOSTAT, UID

UID2 = "12345 0000002-1"
THERMOSTAT2 = {**copy.deepcopy(THERMOSTAT), "UID": UID2, "ain": "12345 0000002", "name": "Bathroom"}
DEVICE2 = {**DEVICE, "UID": "12345 0000002", "ain": "12345 0000002", "name": "Bathroom", "unitUids": [UID2]}


@pytest.mark.parametrize("before", [[], [THERMOSTAT]])
async def test_thermostat_added_after_setup(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, before: list[dict[str, Any]]
) -> None:
    mock_api.get_units.side_effect = lambda: before
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    assert config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get("number.bathroom_comfort_temperature") is None

    mock_api.get_units.side_effect = lambda: [THERMOSTAT, THERMOSTAT2]
    mock_api.get_devices.side_effect = lambda: [DEVICE, DEVICE2]
    presets = config_entry.runtime_data.presets
    await presets.async_refresh()
    await hass.async_block_till_done()

    entries = er.async_entries_for_config_entry(er.async_get(hass), config_entry.entry_id)
    for uid in (UID, UID2):
        own = [entry for entry in entries if entry.unique_id.startswith(uid)]
        assert len(own) == 6
        # Schedule and model do not wait for the next regular poll
        assert all(hass.states.get(entry.entity_id).state != STATE_UNAVAILABLE for entry in own)
    device = next(
        device
        for device in dr.async_entries_for_config_entry(dr.async_get(hass), config_entry.entry_id)
        if (DOMAIN, "12345 0000002") in device.identifiers
    )
    assert device.model == DEVICE2["productName"]

    # Known thermostats are neither added nor loaded again
    reads = mock_api.get_unit_config.await_count
    await presets.async_refresh()
    await hass.async_block_till_done()
    assert mock_api.get_unit_config.await_count == reads


@pytest.mark.parametrize("deleted", [True, False])
async def test_thermostat_comes_back(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
    caplog: pytest.LogCaptureFixture,
    deleted: bool,
) -> None:
    """Paired again after its device was deleted, or only missing for a while."""
    mock_api.get_units.side_effect = lambda: [THERMOSTAT, THERMOSTAT2]
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    presets = config_entry.runtime_data.presets

    async def poll(units: list[dict[str, Any]]) -> None:
        mock_api.get_units.side_effect = lambda: units
        await presets.async_refresh()
        await hass.async_block_till_done()

    await poll([THERMOSTAT])
    assert hass.states.get("number.bathroom_comfort_temperature").state == STATE_UNAVAILABLE
    if deleted:
        device_id = er.async_get(hass).async_get("number.bathroom_comfort_temperature").device_id
        device_registry.async_remove_device(device_id)
        await hass.async_block_till_done()
        assert hass.states.get("number.bathroom_comfort_temperature") is None
        await poll([THERMOSTAT])

    await poll([THERMOSTAT, THERMOSTAT2])

    entries = er.async_entries_for_config_entry(er.async_get(hass), config_entry.entry_id)
    own = [entry for entry in entries if entry.unique_id.startswith(UID2)]
    assert len(own) == 6
    assert all(hass.states.get(entry.entity_id).state != STATE_UNAVAILABLE for entry in own)
    assert "does not generate unique IDs" not in caplog.text
