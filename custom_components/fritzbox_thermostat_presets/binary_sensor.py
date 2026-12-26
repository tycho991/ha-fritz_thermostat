"""Binary sensor that shows whether a holiday period is running."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import (
    ScheduleCoordinator,
    ThermostatPresetsConfigEntry,
    ThermostatPresetsCoordinator,
    box_holiday_temperature,
)
from .entity import async_add_thermostat_entities, thermostat_device_info

ATTR_PERIODS = "periods"
ATTR_TEMPERATURE = "temperature"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ThermostatPresetsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_thermostat_entities(
        entry, async_add_entities, lambda uid: [HolidayActiveSensor(runtime.presets, runtime.schedule, uid)]
    )


class HolidayActiveSensor(CoordinatorEntity[ThermostatPresetsCoordinator], BinarySensorEntity):
    """On while the FRITZ!Box runs a holiday period (``isHolidayActive`` of the overview)."""

    _attr_has_entity_name = True
    _attr_translation_key = "holiday_active"
    # The list changes rarely; keep it out of a new database row at every state change
    _unrecorded_attributes = frozenset({ATTR_PERIODS})

    def __init__(self, presets: ThermostatPresetsCoordinator, schedule: ScheduleCoordinator, uid: str) -> None:
        super().__init__(presets)
        self._schedule = schedule
        self._uid = uid
        self._attr_unique_id = f"{uid}_holiday_active"
        self._attr_device_info = thermostat_device_info(presets.data[uid], uid)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        # Periods and temperature come from the unit configuration
        self.async_on_remove(self._schedule.async_add_listener(self._handle_coordinator_update))

    @property
    def available(self) -> bool:
        return super().available and self._uid in (self.coordinator.data or {})

    @property
    def is_on(self) -> bool | None:
        thermostat = (self.coordinator.data[self._uid].get("interfaces") or {}).get("thermostatInterface") or {}
        active = thermostat.get("isHolidayActive")
        return active if isinstance(active, bool) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        config = (self._schedule.data or {}).get(self._uid)
        # Unknown, not "no holiday": the configuration was never read or is too old to show
        if config is None or not self._schedule.last_update_success:
            return {ATTR_PERIODS: None, ATTR_TEMPERATURE: None}
        periods = self._schedule.periods.get(self._uid) or []
        return {
            ATTR_PERIODS: [period.as_attribute() for period in periods],
            ATTR_TEMPERATURE: box_holiday_temperature(config),
        }
