"""Holiday periods of FRITZ!DECT thermostats: year minutes, year assignment and rules.

FRITZ!Box: ``holidayPeriods = {"temperature": {...}, "periods": [{"startTime", "endTime"}]}`` with
times in minutes since 1 January 00:00 without a year; 29 February is always counted. Both times
are exact wall clock times (the box does not use "until the end of the day" as documented), and
``startTime > endTime`` spans New Year. Overlaps are checked by the box on the circle of one year.

Pure functions without Home Assistant dependencies.
"""

from __future__ import annotations

from calendar import isleap
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta, tzinfo
import math
from typing import Any

MINUTES_PER_DAY = 24 * 60
# 29 February is always counted: the year circle has 366 days
MINUTES_PER_YEAR = 366 * MINUTES_PER_DAY
MAX_PERIODS = 4
MAX_DURATION = timedelta(days=365)

_REFERENCE = date(2000, 1, 1)  # a leap year


class HolidayError(ValueError):
    """A holiday period violates the rules of the FRITZ! Smart Home REST API.

    ``translation_key`` and ``placeholders`` match the exceptions in translations/*.json.
    """

    def __init__(self, translation_key: str, **placeholders: str) -> None:
        details = ", ".join(f"{key}={value}" for key, value in placeholders.items())
        super().__init__(f"{translation_key} ({details})" if details else translation_key)
        self.translation_key = translation_key
        self.placeholders = placeholders


def localize(naive: datetime, tz: tzinfo) -> datetime:
    """Wall clock time in ``tz``; a time in the gap of a DST change moves forward (like the box)."""
    return naive.replace(tzinfo=tz).astimezone(UTC).astimezone(tz)


def year_minutes(moment: datetime, tz: tzinfo) -> int:
    """Minutes since 1 January 00:00 of the wall clock time of ``moment`` in ``tz``."""
    local = moment.astimezone(tz)
    days = (date(2000, local.month, local.day) - _REFERENCE).days
    return days * MINUTES_PER_DAY + local.hour * 60 + local.minute


def from_year_minutes(minutes: int, year: int, tz: tzinfo) -> datetime:
    """Wall clock time of ``minutes`` in ``year``; 29 February in a common year becomes 1 March."""
    days, rest = divmod(minutes % MINUTES_PER_YEAR, MINUTES_PER_DAY)
    day = _REFERENCE + timedelta(days=days)
    if day.month == 2 and day.day == 29 and not isleap(year):
        day = date(year, 3, 1)
    else:
        day = date(year, day.month, day.day)
    return localize(datetime(day.year, day.month, day.day) + timedelta(minutes=rest), tz)


def end_of_day(day: date, tz: tzinfo) -> datetime:
    """Midnight after ``day``: a period "until <date>" lasts until the end of that day."""
    following = day + timedelta(days=1)
    return localize(datetime(following.year, following.month, following.day), tz)


@dataclass(frozen=True)
class Period:
    """A holiday period ``[start, end)`` with the year assigned by the integration."""

    start: datetime
    end: datetime
    start_time: int
    end_time: int

    @classmethod
    def from_datetimes(cls, start: datetime, end: datetime, tz: tzinfo) -> Period:
        return cls(start.astimezone(tz), end.astimezone(tz), year_minutes(start, tz), year_minutes(end, tz))

    @property
    def key(self) -> tuple[int, int]:
        """The period as the FRITZ!Box stores it."""
        return (self.start_time, self.end_time)

    def is_running(self, now: datetime) -> bool:
        return self.start <= now < self.end

    def has_ended(self, now: datetime) -> bool:
        return self.end <= now

    def as_fritz(self) -> dict[str, int]:
        return {"startTime": self.start_time, "endTime": self.end_time}

    def as_attribute(self) -> dict[str, str]:
        return {"start": self.start.isoformat(), "end": self.end.isoformat()}

    def as_store(self) -> dict[str, Any]:
        return {**self.as_fritz_keys(), **self.as_attribute()}

    def as_fritz_keys(self) -> dict[str, int]:
        return {"start_time": self.start_time, "end_time": self.end_time}

    @classmethod
    def from_store(cls, data: Mapping[str, Any]) -> Period:
        return cls(
            datetime.fromisoformat(data["start"]),
            datetime.fromisoformat(data["end"]),
            int(data["start_time"]),
            int(data["end_time"]),
        )


def assign(start_time: int, end_time: int, now: datetime, tz: tzinfo) -> Period:
    """Running occurrence of a FRITZ!Box period, else the next one that has not ended."""
    # startTime >= endTime spans New Year (the box treats equal times as a whole year)
    end_offset = 0 if end_time > start_time else 1
    local_year = now.astimezone(tz).year
    for year in (local_year - 1, local_year, local_year + 1):
        start = from_year_minutes(start_time, year, tz)
        end = from_year_minutes(end_time, year + end_offset, tz)
        if end > now:
            return Period(start, end, start_time, end_time)
    raise AssertionError("unreachable: the occurrence of next year always ends after now")  # pragma: no cover


def reconcile(
    box_periods: Iterable[Mapping[str, Any]], known: Iterable[Period], now: datetime, tz: tzinfo
) -> list[Period]:
    """Periods of the box with the remembered year; unknown periods get the running or next occurrence."""
    remembered = {period.key: period for period in known}
    periods = []
    for entry in box_periods:
        try:
            key = (int(entry["startTime"]), int(entry["endTime"]))
        except (KeyError, TypeError, ValueError):
            continue
        periods.append(remembered.get(key) or assign(*key, now, tz))
    return sorted(periods, key=lambda period: period.start)


def to_fritz(periods: Iterable[Period]) -> list[dict[str, int]]:
    return [period.as_fritz() for period in sorted(periods, key=lambda period: period.start)]


# --- Rules -------------------------------------------------------------------------------------


def _format(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%d %H:%M")


def _is_full_hour(moment: datetime) -> bool:
    return moment.minute == 0 and moment.second == 0 and moment.microsecond == 0


def validate_period(start: datetime, end: datetime, now: datetime) -> None:
    """Rules for a new or changed period (rules 1 to 3 of the design, in this order)."""
    for moment in (start, end):
        if not _is_full_hour(moment):
            raise HolidayError("holiday_not_on_hour", time=_format(moment))
    if end <= now:
        raise HolidayError("holiday_end_in_past", end=_format(end))
    if end <= start:
        raise HolidayError("holiday_end_before_start", start=_format(start), end=_format(end))
    if end - start >= MAX_DURATION:
        raise HolidayError("holiday_too_long", start=_format(start), end=_format(end))
    # The box has no year: it runs the occurrence a year earlier as soon as that has not ended yet
    if from_year_minutes(year_minutes(end, end.tzinfo), end.year - 1, end.tzinfo) > now:
        raise HolidayError("holiday_too_far", end=_format(end))


def validate_temperature(celsius: float, minimum: float, maximum: float, step: float) -> None:
    if not minimum <= celsius <= maximum or round(celsius / step, 6) % 1:
        raise HolidayError("holiday_invalid_temperature", temperature=f"{celsius:g}")


def round_temperature(celsius: float, step: float) -> float:
    """Nearest temperature the box accepts; half a step rounds up."""
    return math.floor(celsius / step + 0.5) * step


def _arc(start_time: int, end_time: int) -> tuple[int, int]:
    """Start and length of a period on the year circle; equal times are a whole year."""
    length = (end_time - start_time) % MINUTES_PER_YEAR or MINUTES_PER_YEAR
    return start_time % MINUTES_PER_YEAR, length


def _arcs_overlap(first: tuple[int, int], second: tuple[int, int]) -> bool:
    (start_a, length_a), (start_b, length_b) = first, second
    return (start_b - start_a) % MINUTES_PER_YEAR < length_a or (start_a - start_b) % MINUTES_PER_YEAR < length_b


def validate_periods(periods: list[Period], summer: Mapping[str, Any] | None) -> None:
    """Rules for the whole list of one thermostat (rules 5 to 7 of the design, in this order)."""
    if len(periods) > MAX_PERIODS:
        raise HolidayError("holiday_too_many", count=str(MAX_PERIODS))
    ordered = sorted(periods, key=lambda period: period.start)
    for index, period in enumerate(ordered):
        for other in ordered[index + 1 :]:
            if _arcs_overlap(_arc(*period.key), _arc(*other.key)):
                raise HolidayError(
                    "holiday_overlap",
                    first=f"{_format(period.start)} – {_format(period.end)}",
                    second=f"{_format(other.start)} – {_format(other.end)}",
                )
    if summer and summer.get("enabled") and "startTime" in summer and "endTime" in summer:
        summer_arc = _arc(int(summer["startTime"]), int(summer["endTime"]))
        for period in ordered:
            if _arcs_overlap(_arc(*period.key), summer_arc):
                raise HolidayError("holiday_summer_overlap", period=f"{_format(period.start)} – {_format(period.end)}")


# --- Changes of a list -------------------------------------------------------------------------


def running(periods: Iterable[Period], now: datetime) -> Period | None:
    return next((period for period in periods if period.is_running(now)), None)


def ended(periods: Iterable[Period], now: datetime) -> list[Period]:
    return [period for period in periods if period.has_ended(now)]


def without(periods: Iterable[Period], removed: Iterable[Period]) -> list[Period]:
    keys = {period.key for period in removed}
    return [period for period in periods if period.key not in keys]


def starting_on(periods: Iterable[Period], day: date) -> list[Period]:
    return [period for period in periods if period.start.date() == day]


def starting_at(periods: Iterable[Period], moment: datetime) -> list[Period]:
    """Periods starting at exactly ``moment``: same wall clock minute and year, without the DST fold."""
    wanted = moment.replace(second=0, microsecond=0)
    return [
        period
        for period in periods
        if period.start.replace(tzinfo=None) == wanted.astimezone(period.start.tzinfo).replace(tzinfo=None)
    ]
