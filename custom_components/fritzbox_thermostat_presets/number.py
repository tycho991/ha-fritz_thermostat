"""Number entities for comfort and eco temperature."""

from __future__ import annotations

from homeassistant.components.number import NumberDeviceClass, NumberEntity
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import FritzAuthError, FritzError, FritzLoginError, describe_error
from .const import DOMAIN, MAX_TEMPERATURE, MIN_TEMPERATURE, TEMPERATURE_STEP
from .coordinator import ScheduleCoordinator, ThermostatPresetsConfigEntry, ThermostatPresetsCoordinator, holiday_config
from .entity import ScheduleEntity, async_add_thermostat_entities, thermostat_device_info
from .holiday import round_temperature

# translation_key -> field in thermostatInterface
TEMPERATURE_KEYS = {
    "comfort_temperature": "comfortTemperature",
    "eco_temperature": "reducedTemperature",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ThermostatPresetsConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    runtime = entry.runtime_data
    async_add_thermostat_entities(
        entry,
        async_add_entities,
        lambda uid: [
            *(ThermostatPresetNumber(runtime.presets, uid, key, api_key) for key, api_key in TEMPERATURE_KEYS.items()),
            HolidayTemperatureNumber(runtime.schedule, uid),
        ],
    )


class ThermostatPresetNumber(CoordinatorEntity[ThermostatPresetsCoordinator], NumberEntity):
    _attr_has_entity_name = True
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = MIN_TEMPERATURE
    _attr_native_max_value = MAX_TEMPERATURE
    _attr_native_step = TEMPERATURE_STEP

    def __init__(self, coordinator: ThermostatPresetsCoordinator, uid: str, translation_key: str, api_key: str) -> None:
        super().__init__(coordinator)
        self._uid = uid
        self._api_key = api_key
        self._attr_translation_key = translation_key
        self._attr_unique_id = f"{uid}_{translation_key}"

        self._attr_device_info = thermostat_device_info(coordinator.data[uid], uid)

    @property
    def available(self) -> bool:
        return super().available and self._uid in self.coordinator.data

    @property
    def native_value(self) -> float | None:
        thermostat = self.coordinator.data[self._uid]["interfaces"]["thermostatInterface"]
        temperature = thermostat.get(self._api_key)
        if not temperature or temperature.get("mode") != "temperature":
            return None
        return temperature.get("celsius")

    async def async_set_native_value(self, value: float) -> None:
        # Home Assistant only checks the limits, not the step
        value = round_temperature(value, TEMPERATURE_STEP)
        try:
            await self.coordinator.api.set_temperature(self._uid, self._api_key, value)
        except FritzLoginError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="login_rejected") from err
        except FritzAuthError as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="missing_rights") from err
        except FritzError as err:
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="set_failed",
                translation_placeholders={"error": describe_error(err)},
            ) from err
        await self.coordinator.async_refresh()


class HolidayTemperatureNumber(ScheduleEntity, NumberEntity):
    """Shared temperature of all holiday periods; without periods the temperature for the next holiday."""

    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_entity_category = EntityCategory.CONFIG
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_min_value = MIN_TEMPERATURE
    _attr_native_max_value = MAX_TEMPERATURE
    _attr_native_step = TEMPERATURE_STEP

    def __init__(self, coordinator: ScheduleCoordinator, uid: str) -> None:
        super().__init__(coordinator, uid, "holiday_temperature")

    @property
    def native_value(self) -> float | None:
        return self.coordinator.holiday_temperature(self._uid)

    async def async_set_native_value(self, value: float) -> None:
        api = self.coordinator.presets.api
        # Home Assistant only checks the limits, not the step
        value = round_temperature(value, TEMPERATURE_STEP)
        reached_box = False
        try:
            async with self.coordinator.holiday_lock:
                try:
                    # Read live and send the periods along unchanged
                    periods = holiday_config(await api.get_unit_config(self._uid)).get("periods") or []
                    reached_box = True
                    if periods:
                        entries = [
                            {"startTime": period["startTime"], "endTime": period["endTime"]} for period in periods
                        ]
                        await api.set_holiday_periods(self._uid, entries, value)
                except FritzLoginError as err:
                    raise HomeAssistantError(translation_domain=DOMAIN, translation_key="login_rejected") from err
                except FritzAuthError as err:
                    raise HomeAssistantError(
                        translation_domain=DOMAIN,
                        translation_key="holiday_missing_rights",
                        translation_placeholders={"thermostats": self.thermostat_name},
                    ) from err
                except FritzError as err:
                    raise HomeAssistantError(
                        translation_domain=DOMAIN,
                        translation_key="holiday_temperature_failed",
                        translation_placeholders={"thermostat": self.thermostat_name, "error": describe_error(err)},
                    ) from err
                # Without periods the box would drop the temperature: only remember it for the next holiday
                await self.coordinator.async_remember_holidays(self._uid, temperature=value)
        finally:
            # Also without periods: the polled data may still hold periods deleted on the box. Also after
            # a failed write: after a timeout the box may have applied it
            if reached_box:
                await self.coordinator.async_refresh()
