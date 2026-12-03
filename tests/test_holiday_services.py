"""Tests for the holiday actions set_holiday, start_absence, end_absence and clear_holidays."""

from __future__ import annotations

import copy
from datetime import datetime
import json
from pathlib import Path
import re
from typing import Any
from unittest.mock import AsyncMock
from zoneinfo import ZoneInfo

from freezegun.api import FrozenDateTimeFactory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets import holiday
from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzRequestError
from custom_components.fritzbox_thermostat_presets.const import DOMAIN

from .conftest import THERMOSTAT, UID, load_unit_config

UID2 = "12345 0000002-1"
THERMOSTAT2 = {**copy.deepcopy(THERMOSTAT), "UID": UID2, "ain": "12345 0000002", "name": "Bathroom"}
NAMES = {UID: "living_room", UID2: "bathroom"}

CHRISTMAS = {"startTime": 510240, "endTime": 4320}  # 20 Dec 08:00 – 4 Jan 00:00
FEBRUARY = {"startTime": 57600, "endTime": 61920}  # 10 Feb 00:00 – 13 Feb 00:00
# 25 Nov 00:00 – 3 Dec 00:00, running on 29 Nov
RUNNING = {"startTime": 473760, "endTime": 485280}
MARCH = {"startTime": 86400, "endTime": 89280}  # 1 Mar – 3 Mar 00:00
APRIL = {"startTime": 131040, "endTime": 133920}  # 1 Apr – 3 Apr 00:00
SUMMER = {"enabled": True, "startTime": 218880, "endTime": 349920}


def berlin(*args: int) -> datetime:
    return datetime(*args, tzinfo=ZoneInfo("Europe/Berlin"))


NOW = berlin(2026, 11, 29, 14, 20)


class FakeBox:
    """Holiday periods per thermostat; an empty list drops the temperature like the real box."""

    def __init__(self, mock_api: AsyncMock) -> None:
        self.periods: dict[str, list[dict[str, int]]] = {UID: [], UID2: []}
        self.celsius: dict[str, float | None] = {UID: None, UID2: None}
        self.summer: dict[str, dict[str, Any]] = {UID: {"enabled": False}, UID2: {"enabled": False}}
        mock_api.get_units.side_effect = lambda: [THERMOSTAT, THERMOSTAT2]
        mock_api.get_unit_config.side_effect = self.get_unit_config
        mock_api.set_holiday_periods.side_effect = self.set_holiday_periods

    def set(self, uid: str, periods: list[dict[str, int]], celsius: float | None = 16) -> None:
        self.periods[uid] = copy.deepcopy(periods)
        self.celsius[uid] = celsius if periods else None

    async def get_unit_config(self, uid: str) -> dict[str, Any]:
        config = load_unit_config()
        config.update(UID=uid, name=THERMOSTAT2["name"] if uid == UID2 else THERMOSTAT["name"])
        thermostat = config["interfaces"]["thermostatInterface"]
        celsius = self.celsius[uid]
        thermostat["holidayPeriods"] = {
            "periods": [{**period, "deleteAfterEndActive": False} for period in self.periods[uid]],
            "temperature": {"mode": "temperature", "celsius": celsius} if celsius else {"mode": "unknown"},
        }
        thermostat["summerPeriod"] = copy.deepcopy(self.summer[uid])
        return config

    async def set_holiday_periods(
        self, uid: str, periods: list[dict[str, int]], temperature: float | None = None
    ) -> None:
        if periods and temperature is None and self.celsius[uid] is None:
            raise FritzRequestError("PUT", "configuration/units/x", 400, "missing temperature")
        self.periods[uid] = copy.deepcopy(periods)
        if temperature is not None:
            self.celsius[uid] = temperature
        if not periods:
            self.celsius[uid] = None


@pytest.fixture
async def box(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> FakeBox:
    await hass.config.async_set_time_zone("Europe/Berlin")
    freezer.move_to(NOW)
    fake = FakeBox(mock_api)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return fake


async def reload_box(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    """Let the integration see changes made directly on the box."""
    await config_entry.runtime_data.schedule.async_refresh()
    await hass.async_block_till_done()


def device_id(hass: HomeAssistant, uid: str) -> str:
    entry = er.async_get(hass).async_get(f"number.{NAMES[uid]}_comfort_temperature")
    assert entry is not None and entry.device_id is not None
    return entry.device_id


async def call(hass: HomeAssistant, service: str, data: dict[str, Any]) -> None:
    await hass.services.async_call(DOMAIN, service, data, blocking=True)


# --- set_holiday ---------------------------------------------------------------------------------


async def test_set_holiday_adds_to_existing(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [FEBRUARY])
    await reload_box(hass, config_entry)

    await call(
        hass,
        "set_holiday",
        {"device_id": device_id(hass, UID), "start": "2026-12-20 08:00:00", "end": "2027-01-04 00:00:00"},
    )

    assert box.periods[UID] == [CHRISTMAS, FEBRUARY]
    assert box.celsius[UID] == 16
    mock_api.set_holiday_periods.assert_awaited_once_with(UID, [CHRISTMAS, FEBRUARY], None)
    # Comfort, eco and timer are not touched
    mock_api.set_temperature.assert_not_awaited()
    mock_api.set_timer.assert_not_awaited()
    mock_api.set_weekly_timer.assert_not_awaited()
    # The entities see the new state right away
    periods = config_entry.runtime_data.schedule.periods[UID]
    assert [(p.start, p.end) for p in periods][0] == (berlin(2026, 12, 20, 8), berlin(2027, 1, 4))


async def test_set_holiday_end_as_date(hass: HomeAssistant, box: FakeBox) -> None:
    await call(
        hass,
        "set_holiday",
        {"device_id": device_id(hass, UID), "start": "2026-12-20 08:00:00", "end": "2027-01-03", "temperature": 16},
    )
    assert box.periods[UID] == [CHRISTMAS]


async def test_set_holiday_not_on_full_hour(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    with pytest.raises(ServiceValidationError) as excinfo:
        await call(
            hass,
            "set_holiday",
            {"device_id": device_id(hass, UID), "start": "2026-12-20 08:30:00", "end": "2027-01-03", "temperature": 16},
        )
    assert excinfo.value.translation_key == "holiday_not_on_hour"
    assert excinfo.value.translation_placeholders == {"time": "2026-12-20 08:30"}
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_temperature_applies_to_all_periods(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [FEBRUARY], 16)
    await reload_box(hass, config_entry)

    await call(
        hass,
        "set_holiday",
        {"device_id": device_id(hass, UID), "start": "2026-12-20 08:00:00", "end": "2027-01-03", "temperature": 15},
    )
    assert box.celsius[UID] == 15
    assert box.periods[UID] == [CHRISTMAS, FEBRUARY]


@pytest.mark.parametrize("temperature", [7.5, 28.5, 15.2])
async def test_invalid_temperature(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, temperature: float) -> None:
    with pytest.raises(ServiceValidationError) as excinfo:
        await call(
            hass,
            "start_absence",
            {"device_id": device_id(hass, UID), "until": "2026-12-28", "temperature": temperature},
        )
    assert excinfo.value.translation_key == "holiday_invalid_temperature"
    mock_api.set_holiday_periods.assert_not_awaited()


# --- start_absence -------------------------------------------------------------------------------


async def test_start_absence_from_current_hour(hass: HomeAssistant, box: FakeBox) -> None:
    await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-12-28", "temperature": 16})
    # 29 Nov 14:00 – 29 Dec 00:00
    assert box.periods[UID] == [{"startTime": 480360, "endTime": 522720}]


async def test_start_absence_until_time(hass: HomeAssistant, box: FakeBox) -> None:
    await call(
        hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-11-29 18:00:00", "temperature": 16}
    )
    assert box.periods[UID] == [{"startTime": 480360, "endTime": 480600}]


async def test_start_absence_until_today(hass: HomeAssistant, box: FakeBox) -> None:
    await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-11-29", "temperature": 16})
    assert box.periods[UID] == [{"startTime": 480360, "endTime": 480960}]  # until 30 Nov 00:00


async def test_start_absence_until_in_past(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-11-29 14:00:00"})
    assert excinfo.value.translation_key == "holiday_end_in_past"
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_start_absence_extends_running_holiday(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [RUNNING, FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-12-06"})

    # Same start, new end 7 Dec 00:00; no second period
    assert box.periods[UID] == [{"startTime": 473760, "endTime": 491040}, FEBRUARY]
    assert box.celsius[UID] == 16


async def test_start_absence_without_known_temperature(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-12-28"})
    assert excinfo.value.translation_key == "holiday_temperature_required"
    assert excinfo.value.translation_placeholders == {"thermostat": "Living room"}
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_start_absence_uses_last_known_temperature(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock
) -> None:
    target = {"device_id": device_id(hass, UID)}
    await call(hass, "start_absence", {**target, "until": "2026-12-28", "temperature": 16})
    await call(hass, "clear_holidays", target)
    assert box.celsius[UID] is None  # the box dropped it

    await call(hass, "start_absence", {**target, "until": "2026-12-28"})

    mock_api.set_holiday_periods.assert_awaited_with(UID, [{"startTime": 480360, "endTime": 522720}], 16)
    assert box.celsius[UID] == 16


# --- end_absence ---------------------------------------------------------------------------------


async def test_end_absence_removes_running_period_only(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [RUNNING, FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "end_absence", {"device_id": device_id(hass, UID)})
    assert box.periods[UID] == [FEBRUARY]


async def test_end_absence_nothing_running(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "end_absence", {"device_id": device_id(hass, UID)})
    mock_api.set_holiday_periods.assert_not_awaited()


# --- clear_holidays ------------------------------------------------------------------------------


async def test_clear_all(hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry) -> None:
    box.set(UID, [CHRISTMAS, FEBRUARY])
    box.set(UID2, [FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "clear_holidays", {"device_id": [device_id(hass, UID), device_id(hass, UID2)]})
    assert box.periods == {UID: [], UID2: []}


async def test_clear_one_period(hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry) -> None:
    box.set(UID, [CHRISTMAS, FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "clear_holidays", {"device_id": device_id(hass, UID), "start": "2027-02-10"})
    assert box.periods[UID] == [CHRISTMAS]


async def test_clear_exact_start_keeps_the_other_period_of_the_day(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry
) -> None:
    morning = {"startTime": 510240, "endTime": 510360}  # 20 Dec 08:00 – 10:00
    evening = {"startTime": 510480, "endTime": 4320}  # 20 Dec 12:00 – 4 Jan 00:00
    box.set(UID, [morning, evening])
    await reload_box(hass, config_entry)

    await call(hass, "clear_holidays", {"device_id": device_id(hass, UID), "start": "2026-12-20 08:00:00"})
    assert box.periods[UID] == [evening]


async def test_clear_date_removes_all_periods_of_the_day(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry
) -> None:
    morning = {"startTime": 510240, "endTime": 510360}
    evening = {"startTime": 510480, "endTime": 4320}
    box.set(UID, [morning, evening, FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "clear_holidays", {"device_id": device_id(hass, UID), "start": "2026-12-20"})
    assert box.periods[UID] == [FEBRUARY]


async def test_clear_exact_start_without_match_names_date_and_time(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [CHRISTMAS])
    await reload_box(hass, config_entry)

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "clear_holidays", {"device_id": device_id(hass, UID), "start": "2026-12-20 09:00:00"})
    assert excinfo.value.translation_key == "holiday_no_period_on"
    assert excinfo.value.translation_placeholders == {"date": "2026-12-20 09:00"}
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_clear_no_matching_period(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    box.set(UID, [CHRISTMAS])
    await reload_box(hass, config_entry)

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "clear_holidays", {"device_id": device_id(hass, UID), "start": "2027-02-10"})
    assert excinfo.value.translation_key == "holiday_no_period_on"
    assert excinfo.value.translation_placeholders == {"date": "2027-02-10"}
    mock_api.set_holiday_periods.assert_not_awaited()


# --- Ended periods -------------------------------------------------------------------------------


async def end_running_period(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory, others: list
) -> None:
    """RUNNING is remembered with its year, then ends before the next refresh of the integration."""
    box.set(UID, [RUNNING, *others])
    await reload_box(hass, config_entry)
    freezer.move_to(berlin(2026, 12, 3, 0, 5))


async def test_ended_period_does_not_count_for_the_limit(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await end_running_period(hass, box, config_entry, freezer, [FEBRUARY, MARCH, APRIL])

    await call(
        hass,
        "set_holiday",
        {"device_id": device_id(hass, UID), "start": "2026-12-20 08:00:00", "end": "2027-01-04 00:00:00"},
    )

    assert box.periods[UID] == [CHRISTMAS, FEBRUARY, MARCH, APRIL]


async def test_same_days_next_year_are_remembered_with_the_new_year(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await end_running_period(hass, box, config_entry, freezer, [])

    await call(
        hass,
        "set_holiday",
        {"device_id": device_id(hass, UID), "start": "2027-11-25 00:00:00", "end": "2027-12-03 00:00:00"},
    )

    assert box.periods[UID] == [RUNNING]
    (remembered,) = config_entry.runtime_data.schedule.periods[UID]
    assert (remembered.start.year, remembered.end.year) == (2027, 2027)


async def test_clear_all_also_removes_ended_periods(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await end_running_period(hass, box, config_entry, freezer, [FEBRUARY])

    await call(hass, "clear_holidays", {"device_id": device_id(hass, UID)})

    assert box.periods[UID] == []


async def test_end_absence_writes_nothing_for_an_ended_period(
    hass: HomeAssistant,
    box: FakeBox,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await end_running_period(hass, box, config_entry, freezer, [])

    await call(hass, "end_absence", {"device_id": device_id(hass, UID)})

    mock_api.set_holiday_periods.assert_not_awaited()


# --- Rules, several targets, targets ------------------------------------------------------------


async def test_one_target_breaks_a_rule_nothing_written(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    full = [{"startTime": 1440 * day, "endTime": 1440 * day + 60} for day in (40, 50, 60, 70)]
    box.set(UID2, full)
    await reload_box(hass, config_entry)

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(
            hass,
            "set_holiday",
            {
                "device_id": [device_id(hass, UID), device_id(hass, UID2)],
                "start": "2026-12-20 08:00:00",
                "end": "2027-01-03",
                "temperature": 16,
            },
        )
    assert excinfo.value.translation_key == "holiday_too_many"
    assert excinfo.value.translation_placeholders == {"thermostat": "Bathroom", "count": "4"}
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_overlap(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry) -> None:
    box.set(UID, [CHRISTMAS])
    await reload_box(hass, config_entry)

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(
            hass,
            "set_holiday",
            {"device_id": device_id(hass, UID), "start": "2026-12-28 00:00:00", "end": "2027-01-05"},
        )
    assert excinfo.value.translation_key == "holiday_overlap"
    assert excinfo.value.translation_placeholders["thermostat"] == "Living room"
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_summer_period_overlap(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    box.summer[UID] = SUMMER
    await reload_box(hass, config_entry)

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(
            hass,
            "set_holiday",
            {"device_id": device_id(hass, UID), "start": "2027-08-25 00:00:00", "end": "2027-09-05", "temperature": 16},
        )
    assert excinfo.value.translation_key == "holiday_summer_overlap"
    mock_api.set_holiday_periods.assert_not_awaited()


async def test_target_area(hass: HomeAssistant, box: FakeBox) -> None:
    area = ar.async_get(hass).async_create("Wohnung")
    dev_reg = dr.async_get(hass)
    for uid in (UID, UID2):
        dev_reg.async_update_device(device_id(hass, uid), area_id=area.id)

    await call(hass, "start_absence", {"area_id": area.id, "until": "2026-12-28", "temperature": 16})
    assert box.periods[UID] == box.periods[UID2] == [{"startTime": 480360, "endTime": 522720}]


async def test_target_without_thermostat(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    other_entry = MockConfigEntry(domain="other")
    other_entry.add_to_hass(hass)
    other = dr.async_get(hass).async_get_or_create(config_entry_id=other_entry.entry_id, identifiers={("other", "x")})

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "end_absence", {"device_id": other.id})
    assert excinfo.value.translation_key == "no_thermostats"


# --- Errors of the box ---------------------------------------------------------------------------


async def test_missing_rights(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    mock_api.set_holiday_periods.side_effect = FritzAuthError("denied")
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-12-28", "temperature": 16})
    assert excinfo.value.translation_key == "holiday_missing_rights"
    assert excinfo.value.translation_placeholders == {"thermostats": "Living room"}


async def test_box_rejects(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    body = (
        '{"errors":[{"message":"item conflict: \'holidayPeriod #1\' and \'holidayPeriod #2\' are overlapping",'
        '"field":"holidayPeriods","code":2007}]}'
    )
    mock_api.set_holiday_periods.side_effect = FritzRequestError("PUT", "configuration/units/x", 400, body)
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-12-28", "temperature": 16})
    assert excinfo.value.translation_key == "set_holiday_failed"
    assert excinfo.value.translation_placeholders["errors"] == (
        "Living room: HTTP 400: item conflict: 'holidayPeriod #1' and 'holidayPeriod #2' are overlapping "
        "(holidayPeriods)"
    )


async def test_logs_previous_periods(
    hass: HomeAssistant, box: FakeBox, config_entry: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    box.set(UID, [FEBRUARY])
    await reload_box(hass, config_entry)

    await call(hass, "clear_holidays", {"device_id": device_id(hass, UID)})
    assert "Previous holiday periods of Living room" in caplog.text
    assert "57600" in caplog.text


# --- Translations --------------------------------------------------------------------------------


def test_every_holiday_error_is_translated() -> None:
    component = Path(holiday.__file__).parent
    source = (component / "holiday.py").read_text(encoding="utf-8")
    source += (component / "holiday_services.py").read_text(encoding="utf-8")
    keys = set(re.findall(r'"(holiday_[a-z_]+|set_holiday_failed)"', source))
    assert {"holiday_overlap", "holiday_missing_rights", "holiday_no_period_on", "set_holiday_failed"} <= keys
    for language in ("en", "de"):
        exceptions = json.loads((component / "translations" / f"{language}.json").read_text(encoding="utf-8"))[
            "exceptions"
        ]
        for key in keys:
            assert key in exceptions, (language, key)
        # Same placeholders in both languages
        english = json.loads((component / "translations" / "en.json").read_text(encoding="utf-8"))["exceptions"]
        for key in keys:
            placeholders = set(re.findall(r"{(\w+)}", exceptions[key]["message"]))
            assert placeholders == set(re.findall(r"{(\w+)}", english[key]["message"])), (language, key)


async def test_rejected_action_does_not_reload(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    calls = mock_api.get_unit_config.await_count
    with pytest.raises(ServiceValidationError):
        await call(hass, "start_absence", {"device_id": device_id(hass, UID), "until": "2026-12-28"})
    assert mock_api.get_unit_config.await_count == calls + 1  # the live read only
