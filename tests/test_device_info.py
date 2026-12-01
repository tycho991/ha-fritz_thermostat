"""Tests for manufacturer, model and firmware of the thermostat devices."""

from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.api import FritzConnectionError, device_details
from custom_components.fritzbox_thermostat_presets.const import DOMAIN
from custom_components.fritzbox_thermostat_presets.diagnostics import async_get_config_entry_diagnostics

from .conftest import DEVICE, THERMOSTAT

AIN = THERMOSTAT["ain"]


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def thermostat_device(hass: HomeAssistant) -> dr.DeviceEntry:
    (device,) = [device for device in dr.async_get(hass).devices if (DOMAIN, AIN) in device.identifiers]
    return device


def test_device_details() -> None:
    assert device_details(DEVICE) == {
        "manufacturer": "AVM",
        "model": "FRITZ!Smart Thermo 301",
        "model_id": "0x60007",
        "sw_version": "05.34",
    }
    # Missing, blank and non-text values are left out, text is stripped
    assert device_details({"productName": " FRITZ!Smart Thermo 301 ", "firmwareVersion": "", "manufacturer": None}) == {
        "model": "FRITZ!Smart Thermo 301"
    }
    assert device_details({"hardwareModelId": 7}) == {}


async def test_device_shows_model_and_firmware(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)

    device = thermostat_device(hass)
    assert (device.manufacturer, device.model, device.model_id, device.sw_version) == (
        "AVM",
        "FRITZ!Smart Thermo 301",
        "0x60007",
        "05.34",
    )
    assert device.name == "Living room"


async def test_firmware_update_is_taken_over(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)

    mock_api.get_devices.side_effect = lambda: [{**DEVICE, "firmwareVersion": "05.40"}]
    await config_entry.runtime_data.schedule.async_refresh()

    assert thermostat_device(hass).sw_version == "05.40"


async def test_device_found_by_device_uid(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    """The unit names its device; the device UID need not be the AIN of the unit."""
    mock_api.get_units.side_effect = lambda: [{**THERMOSTAT, "deviceUid": "device-1"}]
    mock_api.get_devices.side_effect = lambda: [{**DEVICE, "UID": "device-1"}]
    await setup_integration(hass, config_entry)

    assert thermostat_device(hass).model == "FRITZ!Smart Thermo 301"


async def test_without_devices_setup_works_and_values_are_kept(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, caplog: pytest.LogCaptureFixture
) -> None:
    mock_api.get_devices.side_effect = FritzConnectionError("no devices")
    await setup_integration(hass, config_entry)

    device = thermostat_device(hass)
    assert device.model is None
    assert device.manufacturer == "AVM"
    assert config_entry.runtime_data.schedule.last_update_success

    mock_api.get_devices.side_effect = lambda: [DEVICE]
    await config_entry.runtime_data.schedule.async_refresh()
    assert thermostat_device(hass).sw_version == "05.34"

    mock_api.get_devices.side_effect = FritzConnectionError("no devices")
    await config_entry.runtime_data.schedule.async_refresh()
    assert thermostat_device(hass).sw_version == "05.34"
    # Only the device page needs the devices: no warning in the log
    warnings = [record for record in caplog.records if record.levelname == "WARNING"]
    assert not [record for record in warnings if "devices" in record.getMessage()]


async def test_diagnostics_contain_devices_without_push_mail(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)

    device = diagnostics["devices"][DEVICE["UID"]]
    assert device["productName"] == "FRITZ!Smart Thermo 301"
    assert device["pushMail"] == "**REDACTED**"
