"""Actions to read and replace the weekly schedule of FRITZ!DECT thermostats."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_DEVICE_ID
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr, entity_registry as er
import voluptuous as vol

from .api import FritzAuthError, FritzError, FritzLoginError, describe_error
from .const import DOMAIN, LOGGER
from .coordinator import RuntimeData, device_ains
from .schedule import ScheduleError, days_to_fritz, schedule_from_config

try:  # Home Assistant 2025.7+
    from homeassistant.helpers.target import TargetSelection, async_extract_referenced_entity_ids

    def _referenced(hass: HomeAssistant, call: ServiceCall) -> Any:
        return async_extract_referenced_entity_ids(hass, TargetSelection(call.data))

except ImportError:  # pragma: no cover - older Home Assistant
    from homeassistant.helpers.service import async_extract_referenced_entity_ids

    def _referenced(hass: HomeAssistant, call: ServiceCall) -> Any:
        return async_extract_referenced_entity_ids(hass, call)


SERVICE_GET_SCHEDULE = "get_schedule"
SERVICE_SET_SCHEDULE = "set_schedule"
ATTR_SCHEDULE = "schedule"
# Error of a targeted thermostat that cannot be written
UNAVAILABLE = "not available (the FRITZ!Box does not report it or its integration is not loaded)"

GET_SCHEDULE_SCHEMA = cv.make_entity_service_schema({})
# The schedule itself is checked by schedule.py to give translated, specific messages
SET_SCHEDULE_SCHEMA = cv.make_entity_service_schema({vol.Required(ATTR_SCHEDULE): object})


@dataclass(frozen=True)
class Thermostat:
    """A targeted thermostat; without ``uid`` and ``runtime`` if it cannot be reached."""

    device_id: str
    name: str
    uid: str = ""
    runtime: RuntimeData = None  # type: ignore[assignment]


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register the actions of the integration."""

    async def get_schedule(call: ServiceCall) -> ServiceResponse:
        thermostats: dict[str, Any] = {}
        targets, errors = _resolve_thermostats(hass, call)
        for thermostat in targets:
            try:
                config = await thermostat.runtime.presets.api.get_unit_config(thermostat.uid)
            except FritzError as err:
                errors.append((thermostat, err))
                continue
            thermostats[thermostat.device_id] = {"name": thermostat.name, **schedule_from_config(config)}
        if errors and not thermostats:
            _raise_errors(errors, "get_schedule_failed", rights_hint=False)
        return _response("thermostats", thermostats, errors)

    async def set_schedule(call: ServiceCall) -> ServiceResponse:
        try:
            entries = days_to_fritz(call.data[ATTR_SCHEDULE])
        except ScheduleError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key=err.translation_key,
                translation_placeholders=err.placeholders,
            ) from err

        previous: dict[str, Any] = {}
        # Every plan a write was attempted on: after a timeout the box may have applied it anyway
        backups: dict[str, Any] = {}
        # Every entry with an attempted write: after a timeout the box may have applied it
        written: list[RuntimeData] = []
        targets, errors = _resolve_thermostats(hass, call)
        for thermostat in targets:
            api = thermostat.runtime.presets.api
            try:
                async with thermostat.runtime.schedule.timer_lock:
                    # Backup first: never overwrite a schedule we could not save
                    old = {"name": thermostat.name, **schedule_from_config(await api.get_unit_config(thermostat.uid))}
                    LOGGER.info("Previous schedule of %s (%s): %s", thermostat.name, thermostat.uid, old)
                    backups[thermostat.device_id] = old
                    if thermostat.runtime not in written:
                        written.append(thermostat.runtime)
                    await api.set_weekly_timer(thermostat.uid, entries)
            except FritzError as err:
                errors.append((thermostat, err))
                continue
            previous[thermostat.device_id] = old

        for runtime in written:
            await runtime.schedule.async_refresh()
        if errors:
            # Home Assistant records warnings by default, but not the info above
            for old in backups.values():
                LOGGER.warning("Setting a schedule failed; previous schedule of %s: %s", old["name"], old)
        # A failed action has no response: only raise if there is no backup to hand over
        if errors and not (call.return_response and previous):
            _raise_errors(errors, "set_schedule_failed")
        if not call.return_response:
            return None
        response = _response("previous", previous, errors)
        for device_id, failed in response.get("failed", {}).items():
            if device_id in backups:
                failed["previous"] = backups[device_id]
        return response

    hass.services.async_register(
        DOMAIN, SERVICE_GET_SCHEDULE, get_schedule, schema=GET_SCHEDULE_SCHEMA, supports_response=SupportsResponse.ONLY
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_SET_SCHEDULE,
        set_schedule,
        schema=SET_SCHEDULE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )


def _resolve_thermostats(
    hass: HomeAssistant, call: ServiceCall
) -> tuple[list[Thermostat], list[tuple[Thermostat, FritzError]]]:
    """Map devices, areas and entities of the target to thermostats of loaded config entries.

    The second list holds the thermostats that were named as device or entity but cannot be reached,
    as errors of the action. Those that only belong to a targeted area or label are logged.
    """
    selected = _referenced(hass, call)
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)

    device_ids = set(selected.referenced_devices)
    named = set(cv.ensure_list(call.data.get(ATTR_DEVICE_ID)))
    for entity_id in selected.referenced:
        entry = ent_reg.async_get(entity_id)
        if entry is not None and entry.platform == DOMAIN and entry.device_id:
            named.add(entry.device_id)
    for entity_id in selected.referenced | selected.indirectly_referenced:
        entry = ent_reg.async_get(entity_id)
        if entry is not None and entry.platform == DOMAIN and entry.device_id:
            device_ids.add(entry.device_id)

    thermostats: list[Thermostat] = []
    missing: list[tuple[Thermostat, FritzError]] = []
    for device_id in sorted(device_ids):
        device = dev_reg.async_get(device_id)
        if device is None:
            continue
        ains = device_ains(device)
        if not ains:
            continue
        for entry_id in _device_config_entry_ids(device):
            entry = hass.config_entries.async_get_entry(entry_id)
            if entry is None or entry.domain != DOMAIN or entry.state is not ConfigEntryState.LOADED:
                continue
            runtime: RuntimeData = entry.runtime_data
            uid = next(
                (uid for uid, unit in (runtime.presets.data or {}).items() if unit.get("ain", uid) in ains), None
            )
            if uid is not None:
                thermostats.append(Thermostat(device_id, device.name_by_user or device.name or uid, uid, runtime))
                break
        else:
            name = device.name_by_user or device.name or device_id
            if device_id in named:
                missing.append((Thermostat(device_id, name), FritzError(UNAVAILABLE)))
            else:
                LOGGER.warning("Skipping %s: %s", name, UNAVAILABLE)

    if not thermostats:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="no_thermostats")
    return thermostats, missing


def _device_config_entry_ids(device: dr.DeviceEntry) -> list[str]:
    """Config entries of a device without the deprecated ``config_entries`` (gone in HA 2027.10)."""
    if hasattr(device, "config_entry_id"):  # Home Assistant 2026.10+: one config entry per device
        return [device.config_entry_id] if device.config_entry_id else []
    return list(device.config_entries)  # pragma: no cover - older Home Assistant


def _response(key: str, succeeded: dict[str, Any], errors: list[tuple[Thermostat, FritzError]]) -> dict[str, Any]:
    """Response of an action, with the thermostats that failed under ``failed``."""
    response: dict[str, Any] = {key: succeeded}
    if errors:
        response["failed"] = {
            thermostat.device_id: {"name": thermostat.name, "error": describe_error(err)} for thermostat, err in errors
        }
        for thermostat, err in errors:
            LOGGER.warning("Action failed for %s: %s", thermostat.name, describe_error(err))
    return response


def _raise_errors(
    errors: list[tuple[Thermostat, FritzError]],
    translation_key: str,
    rights_hint: bool = True,
    rights_key: str = "schedule_missing_rights",
) -> None:
    if rights_hint and any(isinstance(err, FritzLoginError) for _, err in errors):
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="login_rejected")
    denied = [thermostat.name for thermostat, err in errors if isinstance(err, FritzAuthError)]
    # Only if rights are the only problem; else every error is listed
    if rights_hint and denied and len(denied) == len(errors):
        raise HomeAssistantError(
            translation_domain=DOMAIN,
            translation_key=rights_key,
            translation_placeholders={"thermostats": ", ".join(denied)},
        )
    details = "; ".join(f"{thermostat.name}: {describe_error(err)}" for thermostat, err in errors)
    raise HomeAssistantError(
        translation_domain=DOMAIN, translation_key=translation_key, translation_placeholders={"errors": details}
    )
