"""Convert weekly thermostat timers between the FRITZ!Box format and comfort windows per weekday.

FRITZ!Box: list of switch points ``{"time": <minutes since Monday 00:00>, "temperaturePreset":
"comfort" | "reduced"}``. Home Assistant: ``{"monday": ["06:00-08:00", ...], ..., "sunday": [...]}``,
everything outside a window is the eco (reduced) temperature.

Pure functions without Home Assistant dependencies. Internally a schedule is a set of comfort
intervals ``[start, end)`` on a circle of one week.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
import re
from typing import Any

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
MINUTES_PER_DAY = 24 * 60
MINUTES_PER_WEEK = 7 * MINUTES_PER_DAY
GRID_MINUTES = 15
MAX_SWITCHES_PER_DAY = 4  # per preset and weekday

COMFORT = "comfort"
REDUCED = "reduced"

_WINDOW_RE = re.compile(r"^\s*(\d{1,2}):(\d{2})\s*-\s*(\d{1,2}):(\d{2})\s*$")


class ScheduleError(ValueError):
    """A schedule violates the rules of the FRITZ! Smart Home REST API.

    ``translation_key`` and ``placeholders`` match the exceptions in translations/*.json.
    """

    def __init__(self, translation_key: str, **placeholders: str) -> None:
        details = ", ".join(f"{key}={value}" for key, value in placeholders.items())
        super().__init__(f"{translation_key} ({details})" if details else translation_key)
        self.translation_key = translation_key
        self.placeholders = placeholders


def _format_time(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def _parse_window(day: str, window: Any) -> tuple[int, int]:
    """Return start and end in minutes of the day; an end before the start lies on the next day."""
    match = _WINDOW_RE.match(window) if isinstance(window, str) else None
    if match is None:
        raise ScheduleError("invalid_window", day=day, window=str(window))

    start_h, start_m, end_h, end_m = (int(part) for part in match.groups())
    if start_h > 23 or start_m > 59 or end_h > 24 or end_m > 59 or (end_h == 24 and end_m != 0):
        raise ScheduleError("invalid_window", day=day, window=window)

    start = start_h * 60 + start_m
    end = end_h * 60 + end_m
    if start % GRID_MINUTES or end % GRID_MINUTES:
        raise ScheduleError("not_on_grid", day=day, window=window)
    if start == end:
        raise ScheduleError("invalid_window", day=day, window=window)
    if end < start:
        end += MINUTES_PER_DAY
    return start, end


def days_to_fritz(days: Any) -> list[dict[str, Any]]:
    """Convert comfort windows per weekday into a validated FRITZ!Box weekly timer list."""
    if not isinstance(days, Mapping):
        raise ScheduleError("invalid_schedule")
    for day in days:
        if day not in WEEKDAYS:
            raise ScheduleError("unknown_day", day=str(day))
    for day in WEEKDAYS:
        if day not in days:
            raise ScheduleError("missing_day", day=day)

    # Pieces on the week circle [0, MINUTES_PER_WEEK), each remembering the window it came from
    pieces: list[tuple[int, int, str, str]] = []
    for index, day in enumerate(WEEKDAYS):
        windows = days[day]
        if windows is None:
            windows = []
        if isinstance(windows, str) or not isinstance(windows, list | tuple):
            raise ScheduleError("invalid_window", day=day, window=str(windows))
        for window in windows:
            start, end = _parse_window(day, window)
            start += index * MINUTES_PER_DAY
            end += index * MINUTES_PER_DAY
            if end > MINUTES_PER_WEEK:  # Sunday into Monday
                pieces.append((start, MINUTES_PER_WEEK, day, window))
                pieces.append((0, end - MINUTES_PER_WEEK, day, window))
            else:
                pieces.append((start, end, day, window))

    if not pieces:
        raise ScheduleError("no_comfort")

    pieces.sort()
    intervals: list[list[int]] = []
    previous_end = -1
    for start, end, day, window in pieces:
        if start < previous_end:
            raise ScheduleError("overlapping_windows", day=day, window=window)
        if intervals and start == intervals[-1][1]:
            intervals[-1][1] = end  # touching windows form one comfort period
        else:
            intervals.append([start, end])
        previous_end = end

    if len(intervals) == 1 and intervals[0] == [0, MINUTES_PER_WEEK]:
        entries = [{"time": 0, "temperaturePreset": COMFORT}]
    else:
        if len(intervals) > 1 and intervals[0][0] == 0 and intervals[-1][1] == MINUTES_PER_WEEK:
            # Comfort period across Sunday midnight
            first = intervals.pop(0)
            intervals[-1][1] = first[1]
        entries = []
        for start, end in intervals:
            entries.append({"time": start, "temperaturePreset": COMFORT})
            entries.append({"time": end % MINUTES_PER_WEEK, "temperaturePreset": REDUCED})
        entries.sort(key=lambda entry: entry["time"])

    validate_fritz(entries)
    return entries


def validate_fritz(entries: list[dict[str, Any]]) -> None:
    """Check a FRITZ!Box weekly timer list against the rules of the REST API."""
    if not entries:
        raise ScheduleError("no_comfort")

    times: set[int] = set()
    for entry in entries:
        time = entry.get("time")
        preset = entry.get("temperaturePreset")
        if not isinstance(time, int) or isinstance(time, bool) or not 0 <= time < MINUTES_PER_WEEK:
            raise ScheduleError("invalid_timer", detail=f"time {time!r} outside 0..{MINUTES_PER_WEEK - 1}")
        if time % GRID_MINUTES:
            day = WEEKDAYS[time // MINUTES_PER_DAY]
            raise ScheduleError("not_on_grid", day=day, window=_format_time(time % MINUTES_PER_DAY))
        if preset not in (COMFORT, REDUCED):
            raise ScheduleError("invalid_timer", detail=f"unknown temperaturePreset {preset!r}")
        if time in times:
            raise ScheduleError("invalid_timer", detail=f"duplicate time {time}")
        times.add(time)

    ordered = sorted(entries, key=lambda entry: entry["time"])
    if len(ordered) == 1:
        if ordered[0]["temperaturePreset"] == REDUCED:
            raise ScheduleError("no_comfort")
        if ordered[0]["time"] != 0:
            raise ScheduleError("invalid_timer", detail="a single comfort entry must be at time 0")
        return
    if len(ordered) % 2:
        raise ScheduleError("invalid_timer", detail="odd number of entries")
    for index, entry in enumerate(ordered):
        if entry["temperaturePreset"] == ordered[index - 1]["temperaturePreset"]:
            raise ScheduleError("invalid_timer", detail=f"two consecutive {entry['temperaturePreset']} entries")

    for index, day in enumerate(WEEKDAYS):
        for preset in (COMFORT, REDUCED):
            count = sum(
                1
                for entry in ordered
                if entry["time"] // MINUTES_PER_DAY == index and entry["temperaturePreset"] == preset
            )
            if count > MAX_SWITCHES_PER_DAY:
                raise ScheduleError("too_many_switches", day=day)


def valid_weekly(entries: Any) -> list[dict[str, Any]] | None:
    """Return a weekly timer list if it is non-empty and follows the rules of the REST API, else None."""
    if not isinstance(entries, list) or not entries or not all(isinstance(entry, dict) for entry in entries):
        return None
    try:
        validate_fritz(entries)
    except ScheduleError:
        return None
    return entries


def _switches(entries: list[dict[str, Any]] | None) -> list[tuple[int, str]]:
    """Return the effective switch points ``(minute of week, preset)``, sorted and alternating.

    Tolerates unexpected data: entries without a known preset and an integer time are dropped,
    the rest sorted and repeated presets ignored (the first of a run counts).
    """
    ordered = sorted(
        (
            entry
            for entry in (entries if isinstance(entries, list) else [])
            if isinstance(entry, dict)
            and entry.get("temperaturePreset") in (COMFORT, REDUCED)
            and type(entry.get("time")) is int  # not bool
        ),
        key=lambda entry: entry["time"],
    )
    switches: list[tuple[int, str]] = []
    for entry in ordered:
        if not switches or switches[-1][1] != entry["temperaturePreset"]:
            switches.append((entry["time"] % MINUTES_PER_WEEK, entry["temperaturePreset"]))
    if len(switches) > 1 and switches[0][1] == switches[-1][1]:
        switches.pop(0)  # the preset was already active since the last switch of the week
    return switches


def fritz_to_days(entries: list[dict[str, Any]] | None) -> dict[str, list[str]]:
    """Convert a FRITZ!Box weekly timer list into comfort windows per weekday.

    Windows are split at midnight, so every window lies within its day (``24:00`` as end).
    Tolerates unexpected data: entries are sorted and repeated presets ignored.
    """
    days: dict[str, list[str]] = {day: [] for day in WEEKDAYS}
    switches = _switches(entries)
    if not switches:
        return days
    if len(switches) == 1:
        intervals = [(0, MINUTES_PER_WEEK)] if switches[0][1] == COMFORT else []
    else:
        intervals = []
        for index, (time, preset) in enumerate(switches):
            if preset != COMFORT:
                continue
            end = switches[(index + 1) % len(switches)][0]
            if end <= time:
                end += MINUTES_PER_WEEK
            intervals.append((time, end))

    for start, end in intervals:
        while start < end:
            day_start = start // MINUTES_PER_DAY * MINUTES_PER_DAY
            piece_end = min(end, day_start + MINUTES_PER_DAY)
            day = WEEKDAYS[(day_start // MINUTES_PER_DAY) % 7]
            window_end = piece_end - day_start
            end_text = "24:00" if window_end == MINUTES_PER_DAY else _format_time(window_end)
            days[day].append(f"{_format_time(start - day_start)}-{end_text}")
            start = piece_end

    for windows in days.values():
        windows.sort()
    return days


def schedule_from_config(config: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``{"enabled": bool, "schedule": {...}}`` from a unit configuration."""
    timer = config.get("timer") or {}
    return {
        "enabled": timer.get("timerMode") == "weekly",
        "schedule": fritz_to_days(timer.get("weekly")),
    }


@dataclass(frozen=True)
class Phase:
    """Preset active at a point of the week and the next switch.

    ``next_change`` is a minute of the week after the given minute; it is ``MINUTES_PER_WEEK`` or
    more when the next switch lies in the following week. ``None`` when the preset never changes.
    """

    preset: str
    next_change: int | None = None
    next_preset: str | None = None


def phase_at(entries: list[dict[str, Any]] | None, minute: int) -> Phase:
    """Return the preset of a weekly timer list at ``minute`` (minutes since Monday 00:00).

    The week is a circle: before the first switch point, the preset of the last one is active.
    An empty list means eco all week, like the empty schedule of ``fritz_to_days``.
    """
    switches = _switches(entries)
    if not switches:
        return Phase(REDUCED)
    if len(switches) == 1:
        return Phase(switches[0][1])

    minute %= MINUTES_PER_WEEK
    current = -1  # before the first switch point: the last one of the week is still active
    for index, (time, _) in enumerate(switches):
        if time <= minute:
            current = index
    next_time, next_preset = switches[(current + 1) % len(switches)]
    if next_time <= minute:
        next_time += MINUTES_PER_WEEK
    return Phase(switches[current][1], next_time, next_preset)
