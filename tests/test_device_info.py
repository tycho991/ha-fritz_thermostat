"""Tests for manufacturer, model and firmware of the thermostat devices."""

from datetime import timedelta
from unittest.mock import AsyncMock

from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN, SERVICE_TURN_OFF
from homeassistant.const import ATTR_ENTITY_ID
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.fritzbox_thermostat_presets.api import FritzConnectionError, device_details
from custom_components.fritzbox_thermostat_presets.const import DOMAIN, SCHEDULE_UPDATE_INTERVAL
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
    await config_entry.runtime_data.devices.async_refresh()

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
    assert config_entry.runtime_data.devices.last_update_success
    assert config_entry.runtime_data.schedule.last_update_success

    mock_api.get_devices.side_effect = lambda: [DEVICE]
    await config_entry.runtime_data.devices.async_refresh()
    assert thermostat_device(hass).sw_version == "05.34"

    mock_api.get_devices.side_effect = FritzConnectionError("no devices")
    await config_entry.runtime_data.devices.async_refresh()
    assert thermostat_device(hass).sw_version == "05.34"
    # Only the device page needs the devices: no warning in the log. Only our loggers: on a slow machine
    # asyncio warns about slow tasks and names them after this test, which contains "devices"
    warnings = [r for r in caplog.records if r.levelname == "WARNING" and r.name.startswith("custom_components")]
    assert not [record for record in warnings if "devices" in record.getMessage()]


async def test_diagnostics_contain_devices_without_push_mail(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)

    device = diagnostics["devices"][DEVICE["UID"]]
    assert device["productName"] == "FRITZ!Smart Thermo 301"
    assert device["pushMail"] == "**REDACTED**"


async def test_devices_are_read_every_ten_minutes(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    assert mock_api.get_devices.await_count == 1

    async_fire_time_changed(hass, dt_util.utcnow() + SCHEDULE_UPDATE_INTERVAL + timedelta(seconds=1))
    await hass.async_block_till_done()

    assert mock_api.get_devices.await_count == 2


WEEK = {day: ["06:00-08:00"] for day in ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")}


@pytest.mark.parametrize(
    ("domain", "service", "data"),
    [
        (DOMAIN, "set_schedule", {"schedule": WEEK}),
        (SWITCH_DOMAIN, SERVICE_TURN_OFF, {ATTR_ENTITY_ID: "switch.living_room_schedule_active"}),
        (NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: "number.living_room_holiday_temperature", ATTR_VALUE: 17}),
        (NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: "number.living_room_comfort_temperature", ATTR_VALUE: 21}),
        (DOMAIN, "set_holiday", {"temperature": 16}),
    ],
)
async def test_writing_does_not_read_the_devices(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    domain: str,
    service: str,
    data: dict,
) -> None:
    await setup_integration(hass, config_entry)
    data = dict(data)
    if domain == DOMAIN:
        data["entity_id"] = "number.living_room_comfort_temperature"
    if service == "set_holiday":
        start = (dt_util.now() + timedelta(days=1)).replace(minute=0, second=0, microsecond=0)
        data |= {"start": start.isoformat(), "end": (start + timedelta(days=2)).isoformat()}
    reads = mock_api.get_devices.await_count

    await hass.services.async_call(domain, service, data, blocking=True)

    assert mock_api.get_devices.await_count == reads


async def test_manufacturer_of_the_box_survives_a_reload_without_devices(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    mock_api.get_devices.side_effect = lambda: [{**DEVICE, "manufacturer": "FRITZ!"}]
    await setup_integration(hass, config_entry)
    assert thermostat_device(hass).manufacturer == "FRITZ!"

    mock_api.get_devices.side_effect = FritzConnectionError("no devices")
    await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    assert thermostat_device(hass).manufacturer == "FRITZ!"
    assert thermostat_device(hass).model == "FRITZ!Smart Thermo 301"


async def test_new_device_without_devices_is_avm(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    mock_api.get_devices.side_effect = FritzConnectionError("no devices")
    await setup_integration(hass, config_entry)

    assert thermostat_device(hass).manufacturer == "AVM"
