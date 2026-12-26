"""Switch to activate or deactivate the weekly schedule."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api import FritzAuthError, FritzError, FritzLoginError, describe_error
from .const import DOMAIN
from .coordinator import ScheduleCoordinator, ThermostatPresetsConfigEntry
from .entity import ScheduleEntity, async_add_thermostat_entities
from .schedule import valid_weekly


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ThermostatPresetsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_thermostat_entities(entry, async_add_entities, lambda uid: [ScheduleSwitch(runtime.schedule, uid)])


class ScheduleSwitch(ScheduleEntity, SwitchEntity):
    """On: timerMode weekly. Off: timerMode disabled (manual control at the thermostat)."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: ScheduleCoordinator, uid: str) -> None:
        super().__init__(coordinator, uid, "schedule_enabled")

    @property
    def is_on(self) -> bool | None:
        if self.unit_config is None:
            return None
        return self.timer.get("timerMode") == "weekly"

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._async_set_enabled(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._async_set_enabled(False)

    async def _async_set_enabled(self, enabled: bool) -> None:
        api = self.coordinator.presets.api
        attempted = False
        try:
            async with self.coordinator.timer_lock:
                # Read live: the polled data can be ten minutes old and must not overwrite a newer schedule
                config = await api.get_unit_config(self._uid)
                box_weekly = valid_weekly((config.get("timer") or {}).get("weekly"))
                if enabled:
                    # The FRITZ!Box may drop the list while disabled; then restore the remembered one
                    weekly = box_weekly or self.coordinator.remembered_weekly(self._uid)
                    if weekly is None:
                        raise ServiceValidationError(
                            translation_domain=DOMAIN,
                            translation_key="no_known_schedule",
                            translation_placeholders={"thermostat": self.thermostat_name},
                        )
                    attempted = True
                    await api.set_timer(self._uid, "weekly", weekly)
                else:
                    # Send the current list along so the FRITZ!Box has no reason to drop it
                    attempted = True
                    await api.set_timer(self._uid, "disabled", box_weekly)
        except FritzLoginError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="login_rejected") from err
        except FritzAuthError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="schedule_missing_rights",
                translation_placeholders={"thermostats": self.thermostat_name},
            ) from err
        except FritzError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="switch_schedule_failed",
                translation_placeholders={"thermostat": self.thermostat_name, "error": describe_error(err)},
            ) from err
        finally:
            # Show the state of the FRITZ!Box right away instead of after the next poll, also after a
            # failed write: after a timeout the box may have applied it
            if attempted:
                await self.coordinator.async_refresh()
