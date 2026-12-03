"""Actions for the holiday periods of FRITZ!DECT thermostats."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import AsyncExitStack
from dataclasses import dataclass
from datetime import date, datetime
import re
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .api import FritzError
from .const import DOMAIN, LOGGER, MAX_TEMPERATURE, MIN_TEMPERATURE, TEMPERATURE_STEP
from .coordinator import RuntimeData, box_holiday_temperature, holiday_config
from .holiday import (
    HolidayError,
    Period,
    end_of_day,
    localize,
    running,
    starting_at,
    starting_on,
    to_fritz,
    validate_period,
    validate_periods,
    validate_temperature,
    without,
)
from .services import Thermostat, _raise_errors, _resolve_thermostats

SERVICE_SET_HOLIDAY = "set_holiday"
SERVICE_START_ABSENCE = "start_absence"
SERVICE_END_ABSENCE = "end_absence"
SERVICE_CLEAR_HOLIDAYS = "clear_holidays"
ATTR_START = "start"
ATTR_END = "end"
ATTR_UNTIL = "until"
ATTR_TEMPERATURE = "temperature"

_DATE_RE = re.compile(r"^\s*\d{4}-\d{2}-\d{2}\s*$")


def _moment(value: Any) -> datetime | date:
    """A date and time, or a date meaning "until the end of that day"."""
    if isinstance(value, datetime):
        return value
    if isinstance(value, date):
        return value
    if isinstance(value, str) and _DATE_RE.match(value):
        return cv.date(value.strip())
    return cv.datetime(value)


SET_HOLIDAY_SCHEMA = cv.make_entity_service_schema(
    {
        vol.Required(ATTR_START): cv.datetime,
        vol.Required(ATTR_END): _moment,
        vol.Optional(ATTR_TEMPERATURE): vol.Coerce(float),
    }
)
START_ABSENCE_SCHEMA = cv.make_entity_service_schema(
    {vol.Required(ATTR_UNTIL): _moment, vol.Optional(ATTR_TEMPERATURE): vol.Coerce(float)}
)
END_ABSENCE_SCHEMA = cv.make_entity_service_schema({})
CLEAR_HOLIDAYS_SCHEMA = cv.make_entity_service_schema({vol.Optional(ATTR_START): _moment})


@dataclass
class Change:
    """New holiday periods of one thermostat."""

    periods: list[Period]


# Returns the change for a thermostat (None: nothing to write); may raise HolidayError
type Planner = Callable[[list[Period], datetime], Change | None]


def _aware(value: datetime | date) -> datetime:
    """Time in the zone of Home Assistant; a date means the end of that day."""
    tz = dt_util.get_default_time_zone()
    if not isinstance(value, datetime):
        return end_of_day(value, tz)
    if value.tzinfo is None:
        return localize(value, tz)
    return value.astimezone(tz)


def _validation_error(err: HolidayError, thermostat: Thermostat | None = None) -> ServiceValidationError:
    placeholders = dict(err.placeholders)
    if thermostat is not None:
        placeholders["thermostat"] = thermostat.name
    return ServiceValidationError(
        translation_domain=DOMAIN, translation_key=err.translation_key, translation_placeholders=placeholders
    )


def _checked_temperature(call: ServiceCall) -> float | None:
    temperature = call.data.get(ATTR_TEMPERATURE)
    if temperature is not None:
        try:
            validate_temperature(temperature, MIN_TEMPERATURE, MAX_TEMPERATURE, TEMPERATURE_STEP)
        except HolidayError as err:
            raise _validation_error(err) from err
    return temperature


def _checked_period(start: datetime, end: datetime, now: datetime) -> None:
    try:
        validate_period(start, end, now)
    except HolidayError as err:
        raise _validation_error(err) from err


async def _async_change(hass: HomeAssistant, call: ServiceCall, planner: Planner, temperature: float | None) -> int:
    """Read, plan, check and write the holiday periods of all targeted thermostats.

    Returns the number of thermostats with a change.
    """
    thermostats = _resolve_thermostats(hass, call)
    runtimes: list[RuntimeData] = []
    for thermostat in thermostats:
        if thermostat.runtime not in runtimes:
            runtimes.append(thermostat.runtime)
    runtimes.sort(key=lambda runtime: runtime.schedule.config_entry.entry_id)

    errors: list[tuple[Thermostat, FritzError]] = []
    changed = 0
    written = False
    try:
        async with AsyncExitStack() as stack:
            # Same lock as the cleanup of ended periods; fixed order against deadlocks
            for runtime in runtimes:
                await stack.enter_async_context(runtime.schedule.holiday_lock)

            # Read live: the polled data can be ten minutes old
            configs: list[tuple[Thermostat, dict[str, Any]]] = []
            for thermostat in thermostats:
                try:
                    configs.append((thermostat, await thermostat.runtime.presets.api.get_unit_config(thermostat.uid)))
                except FritzError as err:
                    errors.append((thermostat, err))

            now = dt_util.now()
            plans: list[tuple[Thermostat, dict[str, Any], Change, float | None]] = []
            for thermostat, config in configs:
                schedule = thermostat.runtime.schedule
                try:
                    change = planner(schedule.periods_from_config(thermostat.uid, config), now)
                    if change is None:
                        continue
                    # Ended periods are dropped by this write; they do not count for the rules. Filtered by
                    # has_ended, not by without(): a new period can have the same year minutes as an ended one
                    change = Change([period for period in change.periods if not period.has_ended(now)])
                    thermostat_interface = config.get("interfaces", {}).get("thermostatInterface", {})
                    validate_periods(change.periods, thermostat_interface.get("summerPeriod"))
                    send = _temperature_to_send(thermostat, config, change, temperature)
                except HolidayError as err:
                    # Check every thermostat before writing to any
                    raise _validation_error(err, thermostat) from err
                plans.append((thermostat, config, change, send))

            written = bool(plans)
            for thermostat, config, change, send in plans:
                schedule = thermostat.runtime.schedule
                LOGGER.info(
                    "Previous holiday periods of %s (%s): %s", thermostat.name, thermostat.uid, holiday_config(config)
                )
                try:
                    await thermostat.runtime.presets.api.set_holiday_periods(
                        thermostat.uid, to_fritz(change.periods), send
                    )
                except FritzError as err:
                    errors.append((thermostat, err))
                    continue
                changed += 1
                await schedule.async_remember_holidays(thermostat.uid, change.periods, send)
    finally:
        # After releasing the locks: the refresh takes the lock itself. Also after a failed write,
        # but not after a rejected check: then nothing changed
        if written:
            for runtime in runtimes:
                await runtime.schedule.async_refresh()
                await runtime.presets.async_refresh()

    if errors:
        _raise_errors(errors, "set_holiday_failed", rights_key="holiday_missing_rights")
    return changed


def _temperature_to_send(
    thermostat: Thermostat, config: dict[str, Any], change: Change, temperature: float | None
) -> float | None:
    """Temperature of the action, else none if the box has one, else the last known one."""
    if temperature is not None:
        return temperature
    if not change.periods or box_holiday_temperature(config) is not None:
        return None
    remembered = thermostat.runtime.schedule.remembered_temperature(thermostat.uid)
    if remembered is None:
        raise HolidayError("holiday_temperature_required")
    return remembered


@callback
def async_setup_holiday_services(hass: HomeAssistant) -> None:
    """Register the holiday actions."""

    async def set_holiday(call: ServiceCall) -> None:
        temperature = _checked_temperature(call)
        start = _aware(call.data[ATTR_START])
        end = _aware(call.data[ATTR_END])
        _checked_period(start, end, dt_util.now())
        new = Period.from_datetimes(start, end, dt_util.get_default_time_zone())

        def plan(periods: list[Period], now: datetime) -> Change:
            return Change([*periods, new])

        await _async_change(hass, call, plan, temperature)

    async def start_absence(call: ServiceCall) -> None:
        temperature = _checked_temperature(call)
        now = dt_util.now()
        start = now.replace(minute=0, second=0, microsecond=0)
        end = _aware(call.data[ATTR_UNTIL])
        _checked_period(start, end, now)
        tz = dt_util.get_default_time_zone()

        def plan(periods: list[Period], now: datetime) -> Change | None:
            current = running(periods, now)
            if current is None:
                return Change([*periods, Period.from_datetimes(start, end, tz)])
            if current.end == end and temperature is None:
                return None
            # Extend or shorten the running holiday instead of adding a second one
            validate_period(current.start, end, now)
            return Change([*without(periods, [current]), Period.from_datetimes(current.start, end, tz)])

        await _async_change(hass, call, plan, temperature)

    async def end_absence(call: ServiceCall) -> None:
        def plan(periods: list[Period], now: datetime) -> Change | None:
            current = running(periods, now)
            return None if current is None else Change(without(periods, [current]))

        await _async_change(hass, call, plan, None)

    async def clear_holidays(call: ServiceCall) -> None:
        # A date removes the periods starting on that day, a date with time only the one starting then
        start: date | datetime | None = call.data.get(ATTR_START)
        exact = _aware(start) if isinstance(start, datetime) else None

        def plan(periods: list[Period], now: datetime) -> Change | None:
            if exact is not None:
                removed = starting_at(periods, exact)
            elif start is not None:
                removed = starting_on(periods, start)
            else:
                removed = periods
            return Change(without(periods, removed)) if removed else None

        changed = await _async_change(hass, call, plan, None)
        if start is not None and not changed:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="holiday_no_period_on",
                translation_placeholders={"date": exact.strftime("%Y-%m-%d %H:%M") if exact else start.isoformat()},
            )

    hass.services.async_register(DOMAIN, SERVICE_SET_HOLIDAY, set_holiday, schema=SET_HOLIDAY_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_START_ABSENCE, start_absence, schema=START_ABSENCE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_END_ABSENCE, end_absence, schema=END_ABSENCE_SCHEMA)
    hass.services.async_register(DOMAIN, SERVICE_CLEAR_HOLIDAYS, clear_holidays, schema=CLEAR_HOLIDAYS_SCHEMA)
