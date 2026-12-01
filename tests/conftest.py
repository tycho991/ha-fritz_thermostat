"""Shared fixtures."""

from collections.abc import Generator
import json
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock, patch

from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_USERNAME
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.const import DOMAIN

UID = "12345 0000001-1"
CONFIG = {CONF_HOST: "fritz.box", CONF_USERNAME: "homeassistant", CONF_PASSWORD: "secret"}

FIXTURES = Path(__file__).parent / "fixtures"


def load_unit_config() -> dict[str, Any]:
    """Unit configuration (incl. timer) as returned by configuration/units/{UID}."""
    return json.loads((FIXTURES / "thermostat_config.json").read_text(encoding="utf-8"))


THERMOSTAT = {
    "UID": UID,
    "ain": "12345 0000001",
    "name": "Living room",
    "interfaces": {
        "thermostatInterface": {
            "setPointTemperature": {"mode": "temperature", "celsius": 21.0},
            "comfortTemperature": {"mode": "temperature", "celsius": 22.0},
            "reducedTemperature": {"mode": "temperature", "celsius": 19.0},
        }
    },
}


# The device of the thermostat in overview/devices; product name, model ID, manufacturer and firmware
# as a FRITZ!DECT 301 reports them (FRITZ!OS 8.51), the other fields as in the REST API documentation
DEVICE = {
    "UID": "12345 0000001",
    "ain": "12345 0000001",
    "name": "Living room",
    "productName": "FRITZ!Smart Thermo 301",
    "hardwareModelId": "0x60007",
    "manufacturer": "AVM",
    "firmwareVersion": "05.34",
    "productCategory": "thermostat",
    "unitUids": [UID],
    "pushMail": {"isEnabled": True, "mailAddress": "someone@example.com"},
}


GROUP_UID = "grp000000-0000001"
# A Fritzbox group with the thermostat as member; it must not become a device
GROUP = {
    "UID": GROUP_UID,
    "ain": GROUP_UID,
    "name": "Ground floor",
    "isGroupUnit": True,
    "unitType": "thermostatGroup",
    "interfaces": {"thermostatInterface": THERMOSTAT["interfaces"]["thermostatInterface"]},
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations: None) -> None:
    """Allow loading custom_components in every test."""


@pytest.fixture
def mock_api() -> Generator[AsyncMock]:
    """Patch the API client in setup and config flow."""
    with (
        patch("custom_components.fritzbox_thermostat_presets.FritzSmartHomeApi", autospec=True) as api_cls,
        patch("custom_components.fritzbox_thermostat_presets.config_flow.FritzSmartHomeApi", new=api_cls),
    ):
        api = api_cls.return_value
        api.get_thermostats.return_value = {UID: THERMOSTAT}
        api.get_units.side_effect = lambda: [THERMOSTAT, GROUP]
        api.get_unit_config.side_effect = lambda uid: load_unit_config()
        api.get_devices.side_effect = lambda: [DEVICE]
        yield api


@pytest.fixture
def config_entry() -> MockConfigEntry:
    return MockConfigEntry(domain=DOMAIN, title="fritz.box", unique_id="fritz.box", data=CONFIG)
