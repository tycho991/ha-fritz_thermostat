"""Tests for year minutes, year assignment and rules of holiday periods."""

from __future__ import annotations

import ast
from datetime import date, datetime
import json
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from custom_components.fritzbox_thermostat_presets import holiday
from custom_components.fritzbox_thermostat_presets.holiday import (
    HolidayError,
    Period,
    assign,
    end_of_day,
    ended,
    from_year_minutes,
    reconcile,
    running,
    starting_at,
    starting_on,
    to_fritz,
    validate_period,
    validate_periods,
    validate_temperature,
    without,
    year_minutes,
)

from .conftest import FIXTURES

TZ = ZoneInfo("Europe/Berlin")
SUMMER = {"enabled": True, "startTime": 218880, "endTime": 349920}  # 1 June to 31 August 00:00


def at(year: int, month: int, day: int, hour: int = 0, minute: int = 0) -> datetime:
    return datetime(year, month, day, hour, minute, tzinfo=TZ)


def period(start: datetime, end: datetime) -> Period:
    return Period.from_datetimes(start, end, TZ)


NOW = at(2026, 11, 29, 14, 20)
CHRISTMAS = period(at(2026, 12, 20, 8), at(2027, 1, 4))


# --- Year minutes ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("moment", "minutes"),
    [
        (at(2026, 1, 1), 0),
        (at(2026, 12, 20, 8), 510240),
        (at(2027, 1, 4), 4320),
        (at(2027, 3, 1), 86400),  # 29 February is always counted
        (at(2024, 3, 1), 86400),
        (at(2024, 2, 29, 12), 85680),
        (at(2026, 12, 31, 23), 526980),
        (at(2026, 11, 29, 17), 480540),
    ],
)
def test_year_minutes(moment: datetime, minutes: int) -> None:
    assert year_minutes(moment, TZ) == minutes
    assert from_year_minutes(minutes, moment.year, TZ) == moment


def test_year_minutes_uses_the_wall_clock_of_the_time_zone() -> None:
    assert year_minutes(datetime.fromisoformat("2026-12-20T07:00:00+00:00"), TZ) == 510240


def test_29_february_in_a_common_year_becomes_1_march() -> None:
    assert from_year_minutes(85680, 2027, TZ) == at(2027, 3, 1, 12)


def test_time_in_the_dst_gap_moves_forward() -> None:
    # 2026-03-29 02:00 does not exist in Europe/Berlin
    minutes = year_minutes(at(2026, 3, 29), TZ) + 120
    assert from_year_minutes(minutes, 2026, TZ).isoformat() == "2026-03-29T03:00:00+02:00"


def test_end_of_day_is_the_following_midnight() -> None:
    assert end_of_day(date(2027, 1, 3), TZ) == at(2027, 1, 4)
    assert end_of_day(date(2026, 12, 31), TZ) == at(2027, 1, 1)


def test_period_across_new_year() -> None:
    assert CHRISTMAS.as_fritz() == {"startTime": 510240, "endTime": 4320}


def test_end_is_an_exact_time() -> None:
    hour = assign(480540, 480600, at(2026, 11, 29, 17, 59), TZ)
    assert (hour.start, hour.end) == (at(2026, 11, 29, 17), at(2026, 11, 29, 18))
    assert hour.is_running(at(2026, 11, 29, 17, 59))
    assert not hour.is_running(at(2026, 11, 29, 18))
    assert hour.has_ended(at(2026, 11, 29, 18))


# --- Year assignment ---------------------------------------------------------------------------


def test_assign_future_period() -> None:
    february = assign(year_minutes(at(2027, 2, 10), TZ), year_minutes(at(2027, 2, 13), TZ), NOW, TZ)
    assert (february.start, february.end) == (at(2027, 2, 10), at(2027, 2, 13))


def test_assign_running_period() -> None:
    current = assign(year_minutes(at(2026, 11, 25), TZ), year_minutes(at(2026, 12, 3), TZ), NOW, TZ)
    assert (current.start, current.end) == (at(2026, 11, 25), at(2026, 12, 3))


def test_assign_running_period_across_new_year() -> None:
    current = assign(510240, 4320, at(2027, 1, 2, 12), TZ)
    assert (current.start, current.end) == (at(2026, 12, 20, 8), at(2027, 1, 4))


def test_assign_ended_period_is_next_year() -> None:
    # Ended yesterday: the box would apply it again next year
    past = assign(year_minutes(at(2026, 11, 20), TZ), year_minutes(at(2026, 11, 28), TZ), NOW, TZ)
    assert (past.start, past.end) == (at(2027, 11, 20), at(2027, 11, 28))


def test_same_day_with_start_after_end_spans_new_year() -> None:
    """The box reads 29 Nov 17:00 with endTime 29 Nov 00:00 as a period of almost a year."""
    long = assign(480540, 479520, at(2026, 11, 29, 17, 30), TZ)
    assert (long.start, long.end) == (at(2026, 11, 29, 17), at(2027, 11, 29))


def test_reconcile_keeps_remembered_dates_and_assigns_new_ones() -> None:
    remembered = period(at(2026, 11, 20), at(2026, 11, 28))  # ended, but known: stays in 2026
    box = [{"startTime": 510240, "endTime": 4320, "deleteAfterEndActive": False}, remembered.as_fritz()]
    periods = reconcile(box, [remembered, period(at(2027, 2, 10), at(2027, 2, 13))], NOW, TZ)

    assert periods == [remembered, CHRISTMAS]  # the February period is gone from the box
    assert ended(periods, NOW) == [remembered]


def test_reconcile_skips_broken_entries() -> None:
    assert reconcile([{"startTime": 1}, {"endTime": 2}, {"startTime": "x", "endTime": 3}], [], NOW, TZ) == []


def test_store_round_trip() -> None:
    assert Period.from_store(CHRISTMAS.as_store()) == CHRISTMAS
    assert CHRISTMAS.as_attribute() == {"start": "2026-12-20T08:00:00+01:00", "end": "2027-01-04T00:00:00+01:00"}


def test_list_helpers() -> None:
    february = period(at(2027, 2, 10), at(2027, 2, 13))
    current = period(at(2026, 11, 29, 14), at(2026, 12, 29))
    periods = [february, current, CHRISTMAS]

    assert running(periods, NOW) == current
    assert running([february], NOW) is None
    assert without(periods, [current]) == [february, CHRISTMAS]
    assert starting_on(periods, date(2027, 2, 10)) == [february]
    assert starting_at(periods, at(2027, 2, 10)) == [february]
    assert starting_at(periods, at(2026, 12, 20, 8)) == [CHRISTMAS]
    assert starting_at(periods, at(2026, 12, 20, 9)) == []
    assert starting_at(periods, at(2026, 12, 20, 8).replace(second=30)) == [CHRISTMAS]
    assert starting_at(periods, at(2025, 12, 20, 8)) == []  # same wall clock time, other year
    assert starting_at(periods, at(2026, 12, 20, 7).astimezone(ZoneInfo("UTC")).replace(hour=7)) == [CHRISTMAS]
    assert to_fritz(periods) == [current.as_fritz(), CHRISTMAS.as_fritz(), february.as_fritz()]
    assert set(to_fritz([february])[0]) == {"startTime", "endTime"}


# --- Rules -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("start", "end", "key"),
    [
        (at(2026, 12, 20, 8, 30), at(2027, 1, 4), "holiday_not_on_hour"),
        (at(2026, 12, 20, 8), at(2027, 1, 3, 23, 30), "holiday_not_on_hour"),
        (at(2026, 12, 20, 8), at(2026, 12, 20, 8), "holiday_end_before_start"),
        (at(2026, 12, 20, 8), at(2026, 12, 19), "holiday_end_before_start"),
        (at(2026, 11, 28), at(2026, 11, 29, 14), "holiday_end_in_past"),
        (at(2026, 12, 1), at(2027, 12, 1), "holiday_too_long"),
        (at(2027, 12, 1), at(2027, 12, 3), "holiday_too_far"),
    ],
)
def test_validate_period_rejects(start: datetime, end: datetime, key: str) -> None:
    with pytest.raises(HolidayError) as excinfo:
        validate_period(start, end, NOW)
    assert excinfo.value.translation_key == key


def test_validate_period_accepts() -> None:
    validate_period(at(2026, 12, 20, 8), at(2027, 1, 4), NOW)
    validate_period(at(2026, 11, 29, 14), at(2026, 11, 29, 15), NOW)  # running, ends within the hour
    validate_period(at(2026, 11, 1), at(2026, 12, 1), NOW)  # started in the past


@pytest.mark.parametrize(
    ("now", "start", "end", "accepted"),
    [
        # Starts within a year, but the box would run it in December 2026 already
        (at(2026, 12, 2, 12), at(2027, 12, 1), at(2027, 12, 10), False),
        (at(2026, 12, 2, 12), at(2027, 12, 1), at(2027, 12, 2, 12), True),  # ends exactly one year ahead
        (at(2026, 12, 2, 12), at(2027, 12, 1), at(2027, 12, 2, 13), False),  # one hour more
        (at(2027, 3, 1), at(2028, 2, 25), at(2028, 2, 29), True),  # 29 February counts as 1 March
        (at(2027, 2, 28, 23), at(2028, 2, 25), at(2028, 2, 29), False),
        (at(2026, 12, 2, 12), at(2026, 12, 24), at(2027, 1, 2), True),  # over New Year
        (at(2026, 12, 2, 12), at(2027, 12, 24), at(2028, 1, 2), False),
    ],
)
def test_validate_period_lead_time(now: datetime, start: datetime, end: datetime, accepted: bool) -> None:
    if accepted:
        validate_period(start, end, now)
        return
    with pytest.raises(HolidayError) as excinfo:
        validate_period(start, end, now)
    assert excinfo.value.translation_key == "holiday_too_far"
    assert excinfo.value.placeholders == {"end": end.strftime("%Y-%m-%d %H:%M")}


def test_rule_order_full_hour_first() -> None:
    with pytest.raises(HolidayError) as excinfo:
        validate_period(at(2026, 11, 1, 8, 30), at(2026, 10, 1), NOW)
    assert excinfo.value.translation_key == "holiday_not_on_hour"


@pytest.mark.parametrize("celsius", [7.5, 28.5, 15.3])
def test_validate_temperature_rejects(celsius: float) -> None:
    with pytest.raises(HolidayError) as excinfo:
        validate_temperature(celsius, 8.0, 28.0, 0.5)
    assert excinfo.value.translation_key == "holiday_invalid_temperature"


@pytest.mark.parametrize("celsius", [8.0, 15.5, 28.0])
def test_validate_temperature_accepts(celsius: float) -> None:
    validate_temperature(celsius, 8.0, 28.0, 0.5)


def test_fifth_period() -> None:
    periods = [period(at(2027, month, 1), at(2027, month, 2)) for month in (1, 2, 3, 4, 5)]
    validate_periods(periods[:4], None)
    with pytest.raises(HolidayError) as excinfo:
        validate_periods(periods, None)
    assert excinfo.value.translation_key == "holiday_too_many"


def test_overlap() -> None:
    with pytest.raises(HolidayError) as excinfo:
        validate_periods([CHRISTMAS, period(at(2026, 12, 28), at(2027, 1, 6))], None)
    assert excinfo.value.translation_key == "holiday_overlap"


def test_overlap_on_the_year_circle() -> None:
    """The box has no year: a period next year that hits the same days overlaps."""
    december = period(at(2026, 12, 1), at(2026, 12, 6))
    with pytest.raises(HolidayError):
        validate_periods([december, period(at(2027, 11, 28), at(2027, 12, 3))], None)


def test_period_of_almost_a_year_overlaps_everything() -> None:
    long = assign(480540, 479520, at(2026, 11, 29, 17, 30), TZ)
    with pytest.raises(HolidayError):
        validate_periods([long, period(at(2027, 2, 10), at(2027, 2, 13))], None)


def test_adjacent_periods_do_not_overlap() -> None:
    validate_periods([CHRISTMAS, period(at(2027, 1, 4), at(2027, 1, 6))], None)
    # Accepted by the box: start on the end day of another, after its end
    validate_periods([CHRISTMAS, period(at(2027, 1, 4, 10), at(2027, 1, 6))], None)


def test_summer_period_overlap() -> None:
    late_summer = period(at(2027, 8, 25), at(2027, 9, 6))
    with pytest.raises(HolidayError) as excinfo:
        validate_periods([late_summer], SUMMER)
    assert excinfo.value.translation_key == "holiday_summer_overlap"


def test_summer_period_not_checked_when_disabled() -> None:
    validate_periods([period(at(2027, 8, 25), at(2027, 9, 6))], {**SUMMER, "enabled": False})
    validate_periods([period(at(2027, 8, 25), at(2027, 9, 6))], {"enabled": False})


def test_summer_period_adjacent() -> None:
    validate_periods([period(at(2027, 8, 31), at(2027, 9, 6))], SUMMER)


def test_real_fixture_holiday() -> None:
    config = json.loads((FIXTURES / "thermostat_config_holiday.json").read_text(encoding="utf-8"))
    thermostat = config["interfaces"]["thermostatInterface"]
    periods = reconcile(thermostat["holidayPeriods"]["periods"], [], NOW, TZ)

    assert [(p.start, p.end) for p in periods] == [(at(2026, 12, 20, 8), at(2027, 1, 3))]
    validate_periods(periods, thermostat["summerPeriod"])


def test_no_home_assistant_imports() -> None:
    tree = ast.parse(Path(holiday.__file__).read_text(encoding="utf-8"))
    modules = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    modules |= {node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(module.startswith("homeassistant") for module in modules)
