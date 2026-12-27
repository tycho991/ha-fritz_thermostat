"""Sensor with the current phase of the weekly schedule."""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import CALLBACK_TYPE, HassJob, HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_point_in_time
from homeassistant.util import dt as dt_util

from .coordinator import ScheduleCoordinator, ThermostatPresetsConfigEntry
from .entity import ScheduleEntity, async_add_thermostat_entities
from .schedule import COMFORT, MINUTES_PER_DAY, REDUCED, fritz_to_days, phase_at

ATTR_SCHEDULE = "schedule"
ATTR_NEXT_CHANGE = "next_change"
ATTR_NEXT_PHASE = "next_phase"
ATTR_FRITZBOX_GROUP = "fritzbox_group"

STATE_OFF = "off"
PHASES = {COMFORT: "comfort", REDUCED: "eco"}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ThermostatPresetsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_thermostat_entities(entry, async_add_entities, lambda uid: [ScheduleSensor(runtime.schedule, uid)])


def wall_clock(week_start: date, minute: int, now: datetime) -> datetime:
    """Local time of a minute counted from Monday 00:00 of the week starting at ``week_start``.

    The FRITZ!Box switches at local wall-clock times, so days are added in the calendar, not as
    24 hours: across a daylight saving change the result keeps its time of day.
    """
    day, minute_of_day = divmod(minute, MINUTES_PER_DAY)
    local = datetime.combine(
        week_start + timedelta(days=day), time(minute_of_day // 60, minute_of_day % 60), tzinfo=now.tzinfo
    )
    if dt_util.as_utc(local) <= dt_util.as_utc(now):
        # Repeated hour at the end of daylight saving time: the second occurrence is still ahead
        local = local.replace(fold=1)
    # Normalizes a time skipped at the start of daylight saving time to the valid one
    return dt_util.as_local(dt_util.as_utc(local))


class ScheduleSensor(ScheduleEntity, SensorEntity):
    """Phase of the weekly schedule: comfort, eco or off (schedule disabled)."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["comfort", "eco", STATE_OFF]
    # The schedule changes rarely; keep it out of a new database row at every phase change
    _unrecorded_attributes = frozenset({ATTR_SCHEDULE})

    def __init__(self, coordinator: ScheduleCoordinator, uid: str) -> None:
        super().__init__(coordinator, uid, "schedule")
        self._unsub_timer: CALLBACK_TYPE | None = None
        # A phase change is not worth delaying the shutdown of Home Assistant
        self._switch_job = HassJob(self._handle_switch_time, f"schedule phase {uid}", cancel_on_shutdown=True)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(self._cancel_timer)
        self._update()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._update()
        super()._handle_coordinator_update()

    @callback
    def _handle_switch_time(self, _now: datetime) -> None:
        self._unsub_timer = None
        self._update()
        self.async_write_ha_state()

    @callback
    def _cancel_timer(self) -> None:
        if self._unsub_timer is not None:
            self._unsub_timer()
            self._unsub_timer = None

    def _group_name(self) -> str | None:
        """Name of the Fritzbox group of the thermostat; the Fritzbox UI then shows the group's plan."""
        presets = self.coordinator.presets
        group_uid = (presets.data or {}).get(self._uid, {}).get("groupUid")
        return presets.groups.get(group_uid, group_uid) if group_uid else None

    @callback
    def _update(self) -> None:
        """Calculate state and attributes from the timer and plan the next update."""
        self._cancel_timer()
        if self.unit_config is None:
            self._attr_native_value = None
            self._attr_extra_state_attributes = {}
            return

        entries = self.timer.get("weekly")
        if not isinstance(entries, list):
            entries = []
        attributes = {
            ATTR_SCHEDULE: fritz_to_days(entries) if entries else None,
            ATTR_NEXT_CHANGE: None,
            ATTR_NEXT_PHASE: None,
            ATTR_FRITZBOX_GROUP: self._group_name(),
        }

        if self.timer.get("timerMode") != "weekly":
            self._attr_native_value = STATE_OFF
        else:
            now = dt_util.now()
            phase = phase_at(entries, now.weekday() * MINUTES_PER_DAY + now.hour * 60 + now.minute)
            self._attr_native_value = PHASES[phase.preset]
            if phase.next_change is not None and phase.next_preset is not None:
                next_change = wall_clock(now.date() - timedelta(days=now.weekday()), phase.next_change, now)
                attributes[ATTR_NEXT_CHANGE] = next_change
                attributes[ATTR_NEXT_PHASE] = PHASES[phase.next_preset]
                self._unsub_timer = async_track_point_in_time(self.hass, self._switch_job, next_change)
        self._attr_extra_state_attributes = attributes
