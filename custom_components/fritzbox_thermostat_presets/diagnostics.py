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
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "thermostats": entry.runtime_data.presets.data,
        "groups": entry.runtime_data.presets.groups,
        "unit_configurations": entry.runtime_data.schedule.data,
        "remembered_schedules": entry.runtime_data.schedule.remembered,
        "holidays": entry.runtime_data.schedule.holidays,
        "devices": async_redact_data(entry.runtime_data.schedule.devices, DEVICE_REDACT),
    }
