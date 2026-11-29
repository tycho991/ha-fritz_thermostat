"""Tests for the schedule coordinator and the diagnostics."""

from typing import Any
from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzConnectionError
from custom_components.fritzbox_thermostat_presets.const import DOMAIN, SCHEDULE_UPDATE_INTERVAL
from custom_components.fritzbox_thermostat_presets.diagnostics import async_get_config_entry_diagnostics

from .conftest import GROUP_UID, UID, load_unit_config

COMFORT = "number.living_room_comfort_temperature"
WEEKLY = load_unit_config()["timer"]["weekly"]
NEW_WEEKLY = [{"time": 360, "temperaturePreset": "comfort"}, {"time": 480, "temperaturePreset": "reduced"}]


def store_key(entry: MockConfigEntry) -> str:
    return f"{DOMAIN}.{entry.entry_id}"


def with_timer(mode: str, weekly: Any = None) -> dict[str, Any]:
    config = load_unit_config()
    config["timer"] = {"timerMode": mode} if weekly is None else {"timerMode": mode, "weekly": weekly}
    return config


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

    mock_api.get_units.side_effect = list
    await runtime.presets.async_refresh()
    await runtime.schedule.async_refresh()

    assert runtime.schedule.data == {}


async def test_diagnostics_contain_timer(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)

    assert diagnostics["unit_configurations"][UID]["timer"] == load_unit_config()["timer"]
    assert diagnostics["remembered_schedules"][UID]["weekly"] == load_unit_config()["timer"]["weekly"]
    assert diagnostics["groups"] == {GROUP_UID: "Ground floor"}
    assert diagnostics["entry"][CONF_USERNAME] == "**REDACTED**"
    assert diagnostics["entry"][CONF_PASSWORD] == "**REDACTED**"


# --- Remembered schedules --------------------------------------------------------------------


async def test_remembers_schedule(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, hass_storage: dict[str, Any]
) -> None:
    await setup_integration(hass, config_entry)

    stored = hass_storage[store_key(config_entry)]
    assert stored["version"] == 1
    assert stored["data"][UID]["weekly"] == WEEKLY
    assert config_entry.runtime_data.schedule.remembered_weekly(UID) == WEEKLY


async def test_remembers_list_kept_while_disabled(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, hass_storage: dict[str, Any]
) -> None:
    mock_api.get_unit_config.side_effect = lambda uid: with_timer("disabled", NEW_WEEKLY)
    await setup_integration(hass, config_entry)
    assert hass_storage[store_key(config_entry)]["data"][UID]["weekly"] == NEW_WEEKLY


@pytest.mark.parametrize(
    "timer",
    [
        with_timer("disabled")["timer"],
        with_timer("weekly", [])["timer"],
        with_timer("weekly", [{"time": 360, "temperaturePreset": "comfort"}])["timer"],
        with_timer("weekly", "garbage")["timer"],
    ],
)
async def test_ignores_missing_or_invalid_list(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    timer: dict[str, Any],
) -> None:
    await setup_integration(hass, config_entry)
    schedule = config_entry.runtime_data.schedule

    mock_api.get_unit_config.side_effect = lambda uid: {**load_unit_config(), "timer": timer}
    await schedule.async_refresh()

    assert hass_storage[store_key(config_entry)]["data"][UID]["weekly"] == WEEKLY
    assert schedule.remembered_weekly(UID) == WEEKLY


async def test_unchanged_schedule_is_not_saved_again(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_integration(hass, config_entry)
    updated = hass_storage[store_key(config_entry)]["data"][UID]["updated"]

    freezer.tick(SCHEDULE_UPDATE_INTERVAL)
    await config_entry.runtime_data.schedule.async_refresh()
    assert hass_storage[store_key(config_entry)]["data"][UID]["updated"] == updated

    mock_api.get_unit_config.side_effect = lambda uid: with_timer("weekly", NEW_WEEKLY)
    await config_entry.runtime_data.schedule.async_refresh()
    stored = hass_storage[store_key(config_entry)]["data"][UID]
    assert stored["weekly"] == NEW_WEEKLY
    assert stored["updated"] != updated


async def test_remembered_schedule_survives_restart(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, hass_storage: dict[str, Any]
) -> None:
    hass_storage[store_key(config_entry)] = {
        "version": 1,
        "key": store_key(config_entry),
        "data": {UID: {"weekly": NEW_WEEKLY, "updated": "2026-11-01T00:00:00+00:00"}},
    }
    mock_api.get_unit_config.side_effect = lambda uid: with_timer("disabled")
    await setup_integration(hass, config_entry)

    assert config_entry.runtime_data.schedule.remembered_weekly(UID) == NEW_WEEKLY


async def test_remove_entry_deletes_remembered_schedules(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, hass_storage: dict[str, Any]
) -> None:
    await setup_integration(hass, config_entry)
    assert store_key(config_entry) in hass_storage

    await hass.config_entries.async_remove(config_entry.entry_id)
    await hass.async_block_till_done()

    assert store_key(config_entry) not in hass_storage
