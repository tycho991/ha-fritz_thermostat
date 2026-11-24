"""Tests for the schedule coordinator and the diagnostics."""

from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzConnectionError
from custom_components.fritzbox_thermostat_presets.const import SCHEDULE_UPDATE_INTERVAL
from custom_components.fritzbox_thermostat_presets.diagnostics import async_get_config_entry_diagnostics

from .conftest import UID, load_unit_config

COMFORT = "number.living_room_comfort_temperature"


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_loads_unit_configuration(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    assert config_entry.runtime_data.schedule.data == {UID: load_unit_config()}
    mock_api.get_unit_config.assert_awaited_once_with(UID)


async def test_polls_every_ten_minutes(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> None:
    await setup_integration(hass, config_entry)
    async_fire_time_changed(hass, dt_util.utcnow() + SCHEDULE_UPDATE_INTERVAL)
    await hass.async_block_till_done()
    assert mock_api.get_unit_config.await_count == 2


@pytest.mark.parametrize("side_effect", [FritzConnectionError, FritzAuthError])
async def test_keeps_last_timer_on_error(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, side_effect: type[Exception]
) -> None:
    await setup_integration(hass, config_entry)
    schedule = config_entry.runtime_data.schedule

    mock_api.get_unit_config.side_effect = side_effect("temporary outage")
    await schedule.async_refresh()

    assert schedule.data == {UID: load_unit_config()}
    assert schedule.last_update_success


async def test_setup_works_without_timer_data(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    mock_api.get_unit_config.side_effect = FritzAuthError("no rights")
    await setup_integration(hass, config_entry)

    assert config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get(COMFORT).state == "22.0"
    assert not config_entry.runtime_data.schedule.last_update_success
    # Reauth is left to the presets coordinator
    assert not hass.config_entries.flow.async_progress()


async def test_drops_removed_thermostats(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    runtime = config_entry.runtime_data

    mock_api.get_thermostats.return_value = {}
    await runtime.presets.async_refresh()
    await runtime.schedule.async_refresh()

    assert runtime.schedule.data == {}


async def test_diagnostics_contain_timer(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)

    assert diagnostics["unit_configurations"][UID]["timer"] == load_unit_config()["timer"]
    assert diagnostics["entry"][CONF_USERNAME] == "**REDACTED**"
    assert diagnostics["entry"][CONF_PASSWORD] == "**REDACTED**"
