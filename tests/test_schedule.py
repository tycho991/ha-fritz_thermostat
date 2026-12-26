"""Tests for the conversion between FRITZ!Box timer lists and comfort windows per weekday."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from custom_components.fritzbox_thermostat_presets import schedule
from custom_components.fritzbox_thermostat_presets.schedule import (
    MINUTES_PER_WEEK,
    WEEKDAYS,
    Phase,
    ScheduleError,
    days_to_fritz,
    fritz_to_days,
    phase_at,
    schedule_from_config,
    validate_fritz,
)

from .conftest import load_unit_config


def c(time: int) -> dict:
    return {"time": time, "temperaturePreset": "comfort"}


def r(time: int) -> dict:
    return {"time": time, "temperaturePreset": "reduced"}


def week(**windows: list[str]) -> dict[str, list[str]]:
    return {day: windows.get(day, []) for day in WEEKDAYS}


# --- FRITZ!Box -> days -------------------------------------------------------------------


def test_read_example_plan() -> None:
    assert fritz_to_days([c(360), r(480), c(1800), r(1920)]) == week(monday=["06:00-08:00"], tuesday=["06:00-08:00"])


def test_read_splits_at_midnight() -> None:
    assert fritz_to_days([c(1320), r(1500)]) == week(monday=["22:00-24:00"], tuesday=["00:00-01:00"])


def test_read_sunday_into_monday() -> None:
    assert fritz_to_days([r(360), c(9960)]) == week(sunday=["22:00-24:00"], monday=["00:00-06:00"])


def test_read_always_comfort() -> None:
    assert fritz_to_days([c(0)]) == {day: ["00:00-24:00"] for day in WEEKDAYS}


def test_read_empty_and_missing_timer() -> None:
    assert fritz_to_days([]) == week()
    assert fritz_to_days(None) == week()


def test_read_tolerates_unsorted_and_repeated_presets() -> None:
    assert fritz_to_days([r(480), c(360)]) == week(monday=["06:00-08:00"])
    # A repeated preset changes nothing: comfort from the first comfort to the first reduced entry
    assert fritz_to_days([c(360), c(420), r(480), r(540)]) == week(monday=["06:00-08:00"])


def test_read_multi_day_comfort_period() -> None:
    # Monday 22:00 until Wednesday 06:00
    assert fritz_to_days([c(1320), r(3240)]) == week(
        monday=["22:00-24:00"], tuesday=["00:00-24:00"], wednesday=["00:00-06:00"]
    )


def test_schedule_from_config() -> None:
    config = {"timer": {"timerMode": "disabled", "weekly": [c(360), r(480)]}}
    assert schedule_from_config(config) == {"enabled": False, "schedule": week(monday=["06:00-08:00"])}
    assert schedule_from_config({}) == {"enabled": False, "schedule": week()}
    assert schedule_from_config(load_unit_config())["enabled"] is True


# --- days -> FRITZ!Box -------------------------------------------------------------------


def test_write_example_plan() -> None:
    assert days_to_fritz(week(monday=["06:00-08:00"], tuesday=["06:00-08:00"])) == [
        c(360),
        r(480),
        c(1800),
        r(1920),
    ]


def test_write_window_into_next_day() -> None:
    assert days_to_fritz(week(friday=["22:00-01:00"])) == [c(7080), r(7260)]


def test_write_window_sunday_into_monday() -> None:
    assert days_to_fritz(week(sunday=["22:00-06:00"])) == [r(360), c(9960)]


def test_write_merges_touching_windows_across_week_end() -> None:
    assert days_to_fritz(week(sunday=["20:00-24:00"], monday=["00:00-06:00"])) == [r(360), c(9840)]


def test_write_merges_touching_windows_within_day() -> None:
    assert days_to_fritz(week(monday=["06:00-08:00", "08:00-09:00"])) == [c(360), r(540)]


def test_write_always_comfort() -> None:
    assert days_to_fritz({day: ["00:00-24:00"] for day in WEEKDAYS}) == [c(0)]


def test_write_accepts_unsorted_windows_and_spaces() -> None:
    assert days_to_fritz(week(monday=[" 17:00 - 22:00", "06:00-08:00"])) == [c(360), r(480), c(1020), r(1320)]


@pytest.mark.parametrize(
    ("days", "key", "placeholders"),
    [
        ({day: [] for day in WEEKDAYS if day != "sunday"}, "missing_day", {"day": "sunday"}),
        ({**week(), "funday": []}, "unknown_day", {"day": "funday"}),
        (["06:00-08:00"], "invalid_schedule", {}),
        (week(monday=["06:10-08:00"]), "not_on_grid", {"day": "monday", "window": "06:10-08:00"}),
        (week(tuesday=["6-8"]), "invalid_window", {"day": "tuesday", "window": "6-8"}),
        (week(tuesday=["25:00-26:00"]), "invalid_window", {"day": "tuesday", "window": "25:00-26:00"}),
        (week(tuesday=["24:00-06:00"]), "invalid_window", {"day": "tuesday", "window": "24:00-06:00"}),
        (week(tuesday=["08:00-08:00"]), "invalid_window", {"day": "tuesday", "window": "08:00-08:00"}),
        (week(tuesday="06:00-08:00"), "invalid_window", {"day": "tuesday", "window": "06:00-08:00"}),
        (week(tuesday=[600]), "invalid_window", {"day": "tuesday", "window": "600"}),
        (
            week(wednesday=["06:00-09:00", "08:00-10:00"]),
            "overlapping_windows",
            {"day": "wednesday", "window": "08:00-10:00"},
        ),
        (week(sunday=["22:00-07:00"], monday=["06:00-08:00"]), "overlapping_windows", {"day": "monday"}),
        (week(), "no_comfort", {}),
        (
            week(thursday=["01:00-02:00", "03:00-04:00", "05:00-06:00", "07:00-08:00", "09:00-10:00"]),
            "too_many_switches",
            {"day": "thursday"},
        ),
    ],
)
def test_write_rejects_invalid_schedules(days: object, key: str, placeholders: dict[str, str]) -> None:
    with pytest.raises(ScheduleError) as excinfo:
        days_to_fritz(days)
    assert excinfo.value.translation_key == key
    for name, value in placeholders.items():
        assert excinfo.value.placeholders[name] == value


def test_switch_limit_counts_switch_points_per_day() -> None:
    # Four windows on Monday plus one that only ends on Monday: 4 comfort + 5 reduced switches on Monday
    with pytest.raises(ScheduleError) as excinfo:
        days_to_fritz(
            week(
                monday=["01:00-02:00", "03:00-04:00", "05:00-06:00", "07:00-08:00"],
                sunday=["23:00-00:30"],
            )
        )
    assert excinfo.value.placeholders == {"day": "monday"}
    # Four windows plus a window starting before midnight is fine on the day it starts
    days_to_fritz(week(monday=["01:00-02:00", "03:00-04:00", "05:00-06:00", "22:00-01:00"]))


@pytest.mark.parametrize(
    ("entries", "key"),
    [
        ([], "no_comfort"),
        ([r(0)], "no_comfort"),
        ([c(360)], "invalid_timer"),
        ([c(360), r(360)], "invalid_timer"),
        ([c(360), r(480), c(600)], "invalid_timer"),
        ([c(360), c(480)], "invalid_timer"),
        ([c(10080), r(10095)], "invalid_timer"),
        ([c(361), r(480)], "not_on_grid"),
        ([c(360), {"time": 480, "temperaturePreset": "boost"}], "invalid_timer"),
    ],
)
def test_validate_fritz_rejects(entries: list[dict], key: str) -> None:
    with pytest.raises(ScheduleError) as excinfo:
        validate_fritz(entries)
    assert excinfo.value.translation_key == key


# --- Round trip ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "entries",
    [
        load_unit_config()["timer"]["weekly"],
        [c(360), r(480), c(1800), r(1920)],
        [c(1320), r(1500)],
        [r(360), c(9960)],
        [c(0)],
        [c(1320), r(3240)],
        [r(0), c(9840)],
    ],
)
def test_round_trip_is_lossless(entries: list[dict]) -> None:
    assert days_to_fritz(fritz_to_days(entries)) == sorted(entries, key=lambda entry: entry["time"])


# --- Phase at a point of the week ------------------------------------------------------------

MONDAY_MORNING = [c(360), r(480)]  # monday: ["06:00-08:00"]


def test_phase_inside_comfort_window() -> None:
    assert phase_at(MONDAY_MORNING, 420) == Phase("comfort", 480, "reduced")


def test_phase_outside_windows() -> None:
    # Monday 08:00: the switch point itself already counts
    assert phase_at(MONDAY_MORNING, 480) == Phase("reduced", 360 + MINUTES_PER_WEEK, "comfort")


def test_phase_next_change_in_following_week() -> None:
    assert phase_at(MONDAY_MORNING, 540) == Phase("reduced", 360 + MINUTES_PER_WEEK, "comfort")


def test_phase_before_first_switch_point() -> None:
    assert phase_at(MONDAY_MORNING, 300) == Phase("reduced", 360, "comfort")


def test_phase_across_sunday_midnight() -> None:
    # sunday: ["22:00-24:00"], monday: ["00:00-06:00"]; Monday 03:00
    entries = [r(360), c(9960)]
    assert phase_at(entries, 180) == Phase("comfort", 360, "reduced")
    # Sunday 23:00
    assert phase_at(entries, 10020) == Phase("comfort", 360 + MINUTES_PER_WEEK, "reduced")


def test_phase_always_comfort() -> None:
    assert phase_at([c(0)], 4321) == Phase("comfort")


def test_phase_without_switch_points() -> None:
    assert phase_at([], 600) == Phase("reduced")
    assert phase_at(None, 600) == Phase("reduced")


def test_phase_tolerates_unsorted_and_repeated_presets() -> None:
    assert phase_at([r(480), c(360)], 420) == Phase("comfort", 480, "reduced")
    assert phase_at([c(360), c(420), r(480), r(540)], 450) == Phase("comfort", 480, "reduced")
    assert phase_at([c(360), c(420), r(480), r(540)], 500) == Phase("reduced", 360 + MINUTES_PER_WEEK, "comfort")


def test_phase_matches_fixture_plan() -> None:
    # Real list from a FRITZ!Box: unsorted, starting with Sunday 08:00 (9120)
    entries = load_unit_config()["timer"]["weekly"]
    # Tuesday 08:00 (1920) to 18:00 (2520) is comfort
    assert phase_at(entries, 2500) == Phase("comfort", 2520, "reduced")
    # Sunday 21:00: eco until Monday 08:00 of the next week
    assert phase_at(entries, 9900) == Phase("reduced", 480 + MINUTES_PER_WEEK, "comfort")


def test_module_has_no_home_assistant_dependency() -> None:
    tree = ast.parse(Path(schedule.__file__).read_text(encoding="utf-8"))
    modules = {alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names}
    modules |= {node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}
    assert not any(module.startswith("homeassistant") for module in modules)


@pytest.mark.parametrize(
    "broken",
    [
        {"temperaturePreset": "comfort"},
        {"time": "600", "temperaturePreset": "comfort"},
        {"time": None, "temperaturePreset": "comfort"},
        "comfort",
        None,
    ],
)
def test_read_skips_broken_entries(broken: object) -> None:
    entries = [
        {"time": 360, "temperaturePreset": "comfort"},
        broken,
        {"time": 480, "temperaturePreset": "reduced"},
    ]

    assert schedule.fritz_to_days(entries)["monday"] == ["06:00-08:00"]
    assert schedule.phase_at(entries, 400).preset == "comfort"


@pytest.mark.parametrize("weekly", [5, "weekly", {"time": 360}])
def test_read_tolerates_no_list(weekly: object) -> None:
    assert schedule.schedule_from_config({"timer": {"weekly": weekly}})["schedule"]["monday"] == []
