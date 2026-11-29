"""Tests for the schedule sensor."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fritzbox_thermostat_presets.api import FritzConnectionError
from custom_components.fritzbox_thermostat_presets.schedule import WEEKDAYS
from custom_components.fritzbox_thermostat_presets.sensor import ScheduleSensor

from .conftest import GROUP, GROUP_UID, THERMOSTAT, load_unit_config

SENSOR = "sensor.living_room_schedule"
SWITCH = "switch.living_room_schedule_active"
NUMBERS = ("number.living_room_comfort_temperature", "number.living_room_eco_temperature")
BERLIN = ZoneInfo("Europe/Berlin")

MONDAY_MORNING = [{"time": 360, "temperaturePreset": "comfort"}, {"time": 480, "temperaturePreset": "reduced"}]


def berlin(*args: int) -> datetime:
    return datetime(*args, tzinfo=BERLIN)


def unit(mode: str = "weekly", weekly: Any = MONDAY_MORNING) -> dict[str, Any]:
    config = load_unit_config()
    config["timer"] = {"timerMode": mode} if weekly is None else {"timerMode": mode, "weekly": weekly}
    return config


def week(**windows: list[str]) -> dict[str, list[str]]:
    return {day: windows.get(day, []) for day in WEEKDAYS}


async def setup_at(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    when: datetime,
    config: dict[str, Any] | None = None,
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(when)
    config = unit() if config is None else config
    mock_api.get_unit_config.side_effect = lambda uid: config
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def move_to(hass: HomeAssistant, freezer: FrozenDateTimeFactory, when: datetime) -> None:
    freezer.move_to(when)
    async_fire_time_changed(hass, dt_util.utcnow())
    await hass.async_block_till_done()


async def test_entities_belong_to_thermostat_device(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    entity_registry: er.EntityRegistry,
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0))

    device_ids = {entity_registry.async_get(entity_id).device_id for entity_id in (SENSOR, SWITCH, *NUMBERS)}
    assert len(device_ids) == 1
    assert None not in device_ids


async def test_name_and_unique_id(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    entity_registry: er.EntityRegistry,
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0))

    state = hass.states.get(SENSOR)
    assert state.attributes["friendly_name"] == "Living room Schedule"
    assert state.attributes["options"] == ["comfort", "eco", "off"]
    assert entity_registry.async_get(SENSOR).unique_id == "12345 0000001-1_schedule"
    assert "schedule" in ScheduleSensor._unrecorded_attributes


async def test_inside_comfort_window(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0))

    state = hass.states.get(SENSOR)
    assert state.state == "comfort"
    assert state.attributes["schedule"] == week(monday=["06:00-08:00"])
    assert state.attributes["next_change"] == berlin(2026, 11, 23, 8, 0)
    assert state.attributes["next_phase"] == "eco"


@pytest.mark.parametrize("hour", [8, 9])
async def test_outside_windows_next_change_next_week(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory, hour: int
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, hour, 0))

    state = hass.states.get(SENSOR)
    assert state.state == "eco"
    assert state.attributes["next_change"] == berlin(2026, 11, 30, 6, 0)
    assert state.attributes["next_phase"] == "comfort"


async def test_window_across_sunday_midnight(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    # sunday: ["22:00-24:00"], monday: ["00:00-06:00"]
    weekly = [{"time": 360, "temperaturePreset": "reduced"}, {"time": 9960, "temperaturePreset": "comfort"}]
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 3, 0), unit(weekly=weekly))

    state = hass.states.get(SENSOR)
    assert state.state == "comfort"
    assert state.attributes["next_change"] == berlin(2026, 11, 23, 6, 0)


async def test_always_comfort(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    weekly = [{"time": 0, "temperaturePreset": "comfort"}]
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 3, 0), unit(weekly=weekly))

    state = hass.states.get(SENSOR)
    assert state.state == "comfort"
    assert state.attributes["schedule"] == {day: ["00:00-24:00"] for day in WEEKDAYS}
    assert state.attributes["next_change"] is None
    assert state.attributes["next_phase"] is None


@pytest.mark.parametrize(("weekly", "schedule"), [(MONDAY_MORNING, week(monday=["06:00-08:00"])), (None, None)])
async def test_disabled(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    weekly: list | None,
    schedule: dict | None,
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0), unit("disabled", weekly))

    state = hass.states.get(SENSOR)
    assert state.state == "off"
    assert state.attributes["schedule"] == schedule
    assert state.attributes["next_change"] is None
    assert state.attributes["next_phase"] is None


async def test_unavailable_without_timer_data(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    mock_api.get_unit_config.side_effect = FritzConnectionError("no timer")
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get(SENSOR).state == STATE_UNAVAILABLE
    assert hass.states.get(SWITCH).state == STATE_UNAVAILABLE


async def test_changes_phase_at_switch_time_without_polling(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 59))
    assert hass.states.get(SENSOR).state == "comfort"

    await move_to(hass, freezer, berlin(2026, 11, 23, 7, 59, 59))
    assert hass.states.get(SENSOR).state == "comfort"

    await move_to(hass, freezer, berlin(2026, 11, 23, 8, 0))
    state = hass.states.get(SENSOR)
    assert state.state == "eco"
    assert state.attributes["next_change"] == berlin(2026, 11, 30, 6, 0)
    assert mock_api.get_unit_config.await_count == 1


async def test_takes_new_schedule_after_refresh(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0))

    # monday: ["07:00-09:00"]
    weekly = [{"time": 420, "temperaturePreset": "comfort"}, {"time": 540, "temperaturePreset": "reduced"}]
    mock_api.get_unit_config.side_effect = lambda uid: unit(weekly=weekly)
    await config_entry.runtime_data.schedule.async_refresh()
    await hass.async_block_till_done()

    state = hass.states.get(SENSOR)
    assert state.state == "comfort"
    assert state.attributes["schedule"] == week(monday=["07:00-09:00"])
    assert state.attributes["next_change"] == berlin(2026, 11, 23, 9, 0)

    # The timer of the old schedule (08:00) is gone
    await move_to(hass, freezer, berlin(2026, 11, 23, 8, 0))
    assert hass.states.get(SENSOR).state == "comfort"


# --- Daylight saving time: the FRITZ!Box switches at local wall-clock times -----------------

SUNDAY = 6 * 24 * 60


def sunday(start: int, end: int) -> dict[str, Any]:
    return unit(
        weekly=[
            {"time": SUNDAY + start, "temperaturePreset": "comfort"},
            {"time": SUNDAY + end, "temperaturePreset": "reduced"},
        ]
    )


@pytest.mark.parametrize(
    ("now", "expected"),
    [
        # Spring forward on 2026-03-29, fall back on 2026-10-25
        (berlin(2026, 3, 28, 12, 0), berlin(2026, 3, 29, 6, 0)),
        (berlin(2026, 10, 24, 12, 0), berlin(2026, 10, 25, 6, 0)),
    ],
)
async def test_next_change_keeps_wall_clock_time_across_dst(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    now: datetime,
    expected: datetime,
) -> None:
    await setup_at(hass, mock_api, config_entry, freezer, now, sunday(360, 480))

    next_change = hass.states.get(SENSOR).attributes["next_change"]
    assert next_change == expected
    assert (next_change.hour, next_change.minute) == (6, 0)

    await move_to(hass, freezer, expected)
    assert hass.states.get(SENSOR).state == "comfort"


async def test_switch_time_skipped_by_spring_forward(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    # 02:00 does not exist on 2026-03-29: the change happens at 03:00 summer time
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 3, 28, 12, 0), sunday(120, 480))

    next_change = hass.states.get(SENSOR).attributes["next_change"]
    assert next_change == datetime(2026, 3, 29, 1, 0, tzinfo=dt_util.UTC)
    assert (next_change.hour, next_change.minute) == (3, 0)


async def test_switch_time_in_repeated_hour(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    # 2026-10-25 02:30 for the second time (winter time, 01:30 UTC); comfort starts at 02:45
    now = datetime(2026, 10, 25, 1, 30, tzinfo=dt_util.UTC)
    await setup_at(hass, mock_api, config_entry, freezer, now, sunday(165, 480))

    state = hass.states.get(SENSOR)
    assert state.state == "eco"
    # Ambiguous local times never compare equal across time zones (PEP 495), so compare the text
    assert state.attributes["next_change"].isoformat() == "2026-10-25T02:45:00+01:00"


# --- Fritzbox group ----------------------------------------------------------------------------


async def test_fritzbox_group_attribute(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    mock_api.get_units.side_effect = lambda: [{**THERMOSTAT, "groupUid": GROUP_UID}, GROUP]
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0))

    assert hass.states.get(SENSOR).attributes["fritzbox_group"] == "Ground floor"


@pytest.mark.parametrize("group_uid", [None, ""])
async def test_fritzbox_group_attribute_without_group(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    group_uid: str | None,
) -> None:
    thermostat = dict(THERMOSTAT) if group_uid is None else {**THERMOSTAT, "groupUid": group_uid}
    mock_api.get_units.side_effect = lambda: [thermostat, GROUP]
    await setup_at(hass, mock_api, config_entry, freezer, berlin(2026, 11, 23, 7, 0))

    assert hass.states.get(SENSOR).attributes["fritzbox_group"] is None
