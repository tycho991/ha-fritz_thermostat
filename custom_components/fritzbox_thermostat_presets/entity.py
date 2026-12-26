"""Base entity for the weekly schedule of a thermostat."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ScheduleCoordinator, ThermostatPresetsConfigEntry, device_ains


@callback
def async_add_thermostat_entities(
    entry: ThermostatPresetsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
    create: Callable[[str], Iterable[Entity]],
) -> None:
    """Add the entities of every thermostat, also of those the box reports only later."""
    presets = entry.runtime_data.presets
    known: dict[str, str] = {}  # UID -> AIN

    @callback
    def forget_deleted() -> None:
        """Forget thermostats whose device was deleted, so that they are added when they come back.

        The others keep their entities, which become available again on their own.
        """
        if gone := known.keys() - (presets.data or {}).keys():
            devices = dr.async_entries_for_config_entry(dr.async_get(presets.hass), entry.entry_id)
            ains = {ain for device in devices for ain in device_ains(device)}
            for uid in gone:
                if known[uid] not in ains:
                    del known[uid]

    @callback
    def add_new() -> None:
        forget_deleted()
        new = {uid: unit.get("ain", uid) for uid, unit in (presets.data or {}).items() if uid not in known}
        if new:
            known.update(new)
            async_add_entities([entity for uid in new for entity in create(uid)])

    add_new()
    entry.async_on_unload(presets.async_add_listener(add_new))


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
