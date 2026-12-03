"""Base entity for the weekly schedule of a thermostat."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ScheduleCoordinator


def thermostat_device_info(unit: dict[str, Any], uid: str) -> DeviceInfo:
    """Device of a thermostat, shared by all entities of the integration.

    The manufacturer is not part of it: the device registry keeps the one the box reports, see
    DeviceCoordinator.async_update_device_registry.
    """
    return DeviceInfo(identifiers={(DOMAIN, unit.get("ain", uid))}, name=unit.get("name", uid))


class ScheduleEntity(CoordinatorEntity[ScheduleCoordinator]):
    """Entity of a thermostat device based on its unit configuration (timer)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: ScheduleCoordinator, uid: str, translation_key: str) -> None:
        super().__init__(coordinator)
        self._uid = uid
        self._attr_translation_key = translation_key
        self._attr_unique_id = f"{uid}_{translation_key}"

        unit = coordinator.presets.data[uid]
        self.thermostat_name: str = unit.get("name", uid)
        self._attr_device_info = thermostat_device_info(unit, uid)

    @property
    def unit_config(self) -> dict[str, Any] | None:
        """Unit configuration of the thermostat, None if it was never loaded."""
        return (self.coordinator.data or {}).get(self._uid)

    @property
    def timer(self) -> dict[str, Any]:
        return ((self.unit_config or {}).get("timer")) or {}

    @property
    def available(self) -> bool:
        return super().available and self.unit_config is not None
