"""Tests for the schedule coordinator and the diagnostics."""

import copy
from datetime import datetime, timedelta
import logging
from typing import Any
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzConnectionError
from custom_components.fritzbox_thermostat_presets.const import DOMAIN, SCHEDULE_UPDATE_INTERVAL
from custom_components.fritzbox_thermostat_presets.diagnostics import async_get_config_entry_diagnostics

from .conftest import GROUP_UID, THERMOSTAT, UID, load_unit_config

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


SECOND_UID = "12345 0000002-1"


async def setup_two_thermostats(
    hass: HomeAssistant, mock_api: AsyncMock, entry: MockConfigEntry
) -> dict[str, dict[str, Any]]:
    """Living room (UID) and bathroom (SECOND_UID); returns the unit configurations the box answers with."""
    second = {**copy.deepcopy(THERMOSTAT), "UID": SECOND_UID, "ain": "12345 0000002", "name": "Bathroom"}
    configs = {UID: load_unit_config(), SECOND_UID: {**load_unit_config(), "UID": SECOND_UID}}
    mock_api.get_units.side_effect = lambda: [THERMOSTAT, second]
    mock_api.get_unit_config.side_effect = lambda uid: copy.deepcopy(configs[uid])
    await setup_integration(hass, entry)
    return configs


def fail_for_living_room(mock_api: AsyncMock, configs: dict[str, dict[str, Any]]) -> None:
    async def read(uid: str) -> dict[str, Any]:
        if uid == UID:
            raise FritzConnectionError("GET configuration/units/x returned no JSON (HTTP 200)")
        return copy.deepcopy(configs[uid])

    mock_api.get_unit_config.side_effect = read


async def test_unreadable_response_of_one_thermostat_keeps_only_its_data(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    second_uid = SECOND_UID
    configs = await setup_two_thermostats(hass, mock_api, config_entry)
    schedule = config_entry.runtime_data.schedule
    old_first = copy.deepcopy(schedule.data[UID])

    # The first thermostat answers with a page instead of JSON, the second has a new plan
    configs[second_uid]["timer"] = {"timerMode": "weekly", "weekly": NEW_WEEKLY}

    fail_for_living_room(mock_api, configs)
    await schedule.async_refresh()

    assert schedule.last_update_success
    assert schedule.data[UID] == old_first
    assert schedule.data[second_uid]["timer"]["weekly"] == NEW_WEEKLY


async def test_schedule_expires_per_thermostat_after_25_minutes(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    configs = await setup_two_thermostats(hass, mock_api, config_entry)
    schedule = config_entry.runtime_data.schedule
    living_room, bathroom = "sensor.living_room_schedule", "sensor.bathroom_schedule"
    fail_for_living_room(mock_api, configs)

    freezer.tick(timedelta(minutes=20))
    await schedule.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(living_room).state != STATE_UNAVAILABLE
    assert UID in schedule.data

    freezer.tick(timedelta(minutes=10))
    await schedule.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(living_room).state == STATE_UNAVAILABLE
    assert hass.states.get("switch.living_room_schedule_active").state == STATE_UNAVAILABLE
    assert hass.states.get(bathroom).state != STATE_UNAVAILABLE
    assert UID not in schedule.data

    # The box answers again
    mock_api.get_unit_config.side_effect = lambda uid: copy.deepcopy(configs[uid])
    freezer.tick(timedelta(minutes=10))
    await schedule.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(living_room).state != STATE_UNAVAILABLE
    assert hass.states.get("switch.living_room_schedule_active").state != STATE_UNAVAILABLE


async def test_outage_of_the_schedule_is_logged_once(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    configs = await setup_two_thermostats(hass, mock_api, config_entry)
    schedule = config_entry.runtime_data.schedule
    caplog.clear()
    caplog.set_level(logging.DEBUG)
    fail_for_living_room(mock_api, configs)

    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        await schedule.async_refresh()
    mock_api.get_unit_config.side_effect = lambda uid: copy.deepcopy(configs[uid])
    await schedule.async_refresh()

    warnings = [r for r in caplog.records if r.levelno == logging.WARNING and "timer" in r.getMessage()]
    recoveries = [r for r in caplog.records if r.levelno == logging.INFO and "can be read again" in r.getMessage()]
    assert len(warnings) == 1
    assert "Living room" in warnings[0].getMessage()
    assert len(recoveries) == 1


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


# --- Holiday periods: year assignment, last temperature, cleanup ------------------------------


def holiday_key(entry: MockConfigEntry) -> str:
    return f"{DOMAIN}.{entry.entry_id}.holidays"


def berlin(*args: int) -> datetime:
    return datetime(*args, tzinfo=ZoneInfo("Europe/Berlin"))


def with_holidays(periods: list[dict[str, int]], celsius: float | None = 16) -> dict[str, Any]:
    config = load_unit_config()
    temperature = {"mode": "temperature", "celsius": celsius} if periods and celsius else {"mode": "unknown"}
    config["interfaces"]["thermostatInterface"]["holidayPeriods"] = {"periods": periods, "temperature": temperature}
    return config


CHRISTMAS = {"startTime": 510240, "endTime": 4320}  # 20 Dec 08:00 – 4 Jan 00:00
FEBRUARY = {"startTime": 57600, "endTime": 61920}  # 10 Feb 00:00 – 13 Feb 00:00


class HolidayBox:
    """Holiday periods of one thermostat; an empty list drops the temperature like the real box."""

    def __init__(self, periods: list[dict[str, int]], celsius: float | None = 16) -> None:
        self.periods = periods
        self.celsius = celsius if periods else None

    def get_unit_config(self, uid: str) -> dict[str, Any]:
        return with_holidays(self.periods, self.celsius)

    def set_holiday_periods(self, uid: str, periods: list[dict[str, int]], temperature: float | None = None) -> None:
        self.periods = periods
        if temperature is not None:
            self.celsius = temperature
        if not periods:
            self.celsius = None


async def setup_holiday_box(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    entry: MockConfigEntry,
    box: HolidayBox,
    freezer: FrozenDateTimeFactory,
    when: datetime,
) -> None:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(when)
    mock_api.get_unit_config.side_effect = box.get_unit_config
    mock_api.set_holiday_periods.side_effect = box.set_holiday_periods
    await setup_integration(hass, entry)


async def test_remembers_year_and_temperature(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, berlin(2026, 11, 29, 14))

    stored = hass_storage[holiday_key(config_entry)]
    assert stored["version"] == 1
    assert stored["data"][UID] == {
        "periods": [
            {
                "start_time": 510240,
                "end_time": 4320,
                "start": "2026-12-20T08:00:00+01:00",
                "end": "2027-01-04T00:00:00+01:00",
            }
        ],
        "temperature": 16.0,
    }
    schedule = config_entry.runtime_data.schedule
    assert [(p.start, p.end) for p in schedule.periods[UID]] == [(berlin(2026, 12, 20, 8), berlin(2027, 1, 4))]
    assert schedule.holiday_temperature(UID) == 16.0
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_year_assignment_survives_restart(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    """A remembered period keeps its year even if it looks like next year's to a new observer."""
    hass_storage[holiday_key(config_entry)] = {
        "version": 1,
        "key": holiday_key(config_entry),
        "data": {
            UID: {
                "periods": [
                    {
                        "start_time": 57600,
                        "end_time": 61920,
                        "start": "2027-02-10T00:00:00+01:00",
                        "end": "2027-02-13T00:00:00+01:00",
                    }
                ],
                "temperature": 15.0,
            }
        },
    }
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([FEBRUARY]), freezer, berlin(2027, 2, 11, 12))

    schedule = config_entry.runtime_data.schedule
    assert schedule.periods[UID][0].end == berlin(2027, 2, 13)
    assert schedule.holiday_temperature(UID) == 16.0  # the box has one: it wins
    assert schedule.remembered_temperature(UID) == 16.0


async def test_unchanged_holidays_are_not_saved_again(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, berlin(2026, 11, 29, 14))
    stored = hass_storage[holiday_key(config_entry)]
    hass_storage[holiday_key(config_entry)] = marker = {**stored, "marker": True}

    await config_entry.runtime_data.schedule.async_refresh()
    assert hass_storage[holiday_key(config_entry)] is marker


async def test_remove_entry_deletes_holiday_store(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, berlin(2026, 11, 29, 14))
    assert holiday_key(config_entry) in hass_storage

    await hass.config_entries.async_remove(config_entry.entry_id)
    await hass.async_block_till_done()
    assert holiday_key(config_entry) not in hass_storage


async def test_deletes_ended_period(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    box = HolidayBox([CHRISTMAS, FEBRUARY])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 12, 1, 12))
    schedule = config_entry.runtime_data.schedule

    freezer.move_to(berlin(2027, 1, 3, 23, 50))
    await schedule.async_refresh()
    mock_api.set_holiday_periods.assert_not_awaited()

    freezer.move_to(berlin(2027, 1, 4, 0, 10))
    calls = mock_api.get_unit_config.await_count
    await schedule.async_refresh()

    mock_api.set_holiday_periods.assert_awaited_once_with(UID, [FEBRUARY])
    assert mock_api.get_unit_config.await_count == calls + 2  # regular read, read after deleting
    assert box.periods == [FEBRUARY]
    assert [p.key for p in schedule.periods[UID]] == [(57600, 61920)]
    assert schedule.data[UID]["interfaces"]["thermostatInterface"]["holidayPeriods"]["periods"] == [FEBRUARY]


async def test_last_period_deleted_keeps_temperature(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 12, 1, 12))

    freezer.move_to(berlin(2027, 1, 4, 0, 10))
    await config_entry.runtime_data.schedule.async_refresh()

    assert box.periods == [] and box.celsius is None
    schedule = config_entry.runtime_data.schedule
    assert schedule.periods[UID] == []
    assert schedule.holiday_temperature(UID) == 16.0
    assert hass_storage[holiday_key(config_entry)]["data"][UID]["temperature"] == 16.0


async def test_deletes_ended_period_after_restart(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    hass_storage: dict[str, Any],
    freezer: FrozenDateTimeFactory,
) -> None:
    """Home Assistant was off when the period ended: the remembered year tells it is over."""
    hass_storage[holiday_key(config_entry)] = {
        "version": 1,
        "key": holiday_key(config_entry),
        "data": {
            UID: {
                "periods": [
                    {
                        "start_time": 510240,
                        "end_time": 4320,
                        "start": "2026-12-20T08:00:00+01:00",
                        "end": "2027-01-04T00:00:00+01:00",
                    }
                ],
                "temperature": 16.0,
            }
        },
    }
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2027, 1, 5, 9))

    mock_api.set_holiday_periods.assert_awaited_once_with(UID, [])
    assert box.periods == []


async def test_failed_cleanup_is_retried(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 12, 1, 12))
    schedule = config_entry.runtime_data.schedule

    freezer.move_to(berlin(2027, 1, 4, 0, 10))
    mock_api.set_holiday_periods.side_effect = FritzConnectionError("busy")
    await schedule.async_refresh()
    await schedule.async_refresh()
    warnings = [r for r in caplog.records if r.levelname == "WARNING" and "Could not delete ended" in r.message]
    assert len(warnings) == 1
    assert box.periods == [CHRISTMAS]
    assert schedule.last_update_success

    mock_api.set_holiday_periods.side_effect = box.set_holiday_periods
    await schedule.async_refresh()
    assert box.periods == []
    assert mock_api.set_holiday_periods.await_count == 3


async def test_no_cleanup_with_old_data(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 12, 1, 12))

    freezer.move_to(berlin(2027, 1, 4, 0, 10))
    mock_api.get_unit_config.side_effect = FritzConnectionError("timeout")
    await config_entry.runtime_data.schedule.async_refresh()

    mock_api.set_holiday_periods.assert_not_awaited()


async def test_diagnostics_contain_holidays(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, berlin(2026, 11, 29, 14))
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)

    assert diagnostics["holidays"][UID]["periods"][0]["start_time"] == 510240
    assert diagnostics["holidays"][UID]["periods"][0]["start"] == "2026-12-20T08:00:00+01:00"
    assert diagnostics["holidays"][UID]["temperature"] == 16.0
    holiday = diagnostics["unit_configurations"][UID]["interfaces"]["thermostatInterface"]["holidayPeriods"]
    assert holiday["periods"] == [CHRISTMAS]
