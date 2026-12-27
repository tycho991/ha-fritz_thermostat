"""Diagnostics download (Settings → Devices & services → ⋮ → Download diagnostics)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant

from .coordinator import ThermostatPresetsConfigEntry

TO_REDACT = {CONF_PASSWORD, CONF_USERNAME}
# Push mail settings of a device can hold e-mail addresses
DEVICE_REDACT = {"pushMail"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ThermostatPresetsConfigEntry
) -> dict[str, Any]:
    diagnostics: dict[str, Any] = {"entry": async_redact_data(dict(entry.data), TO_REDACT)}
    runtime = getattr(entry, "runtime_data", None)
    if runtime is None:  # setup failed or retried: still useful for a report
        return diagnostics
    return {
        **diagnostics,
        "thermostats": runtime.presets.data,
        "groups": runtime.presets.groups,
        "unit_configurations": runtime.schedule.data,
        "remembered_schedules": runtime.schedule.remembered,
        "holidays": runtime.schedule.holidays,
        "devices": async_redact_data(runtime.devices.data, DEVICE_REDACT),
    }
