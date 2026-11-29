"""Tests for the number entities."""

from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzConnectionError

from .conftest import UID
from .test_schedule_coordinator import CHRISTMAS, FEBRUARY, HolidayBox, berlin, setup_holiday_box

NOW = berlin(2026, 11, 29, 14)

COMFORT = "number.living_room_comfort_temperature"
ECO = "number.living_room_eco_temperature"


async def setup_integration(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def test_entities(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> None:
    await setup_integration(hass, config_entry)
    assert config_entry.state is ConfigEntryState.LOADED
    assert hass.states.get(COMFORT).state == "22.0"
    assert hass.states.get(ECO).state == "19.0"


async def test_set_value(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> None:
    await setup_integration(hass, config_entry)
    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: COMFORT, ATTR_VALUE: 21.5}, blocking=True
    )
    mock_api.set_temperature.assert_awaited_once_with(UID, "comfortTemperature", 21.5)


async def test_keep_last_value_on_transient_connection_error(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    assert hass.states.get(COMFORT).state == "22.0"

    mock_api.get_units.side_effect = FritzConnectionError("temporary outage")
    await config_entry.runtime_data.presets.async_refresh()
    await hass.async_block_till_done()

    assert hass.states.get(COMFORT).state == "22.0"
    assert hass.states.get(COMFORT).state != "unavailable"


@pytest.mark.parametrize("side_effect", [FritzAuthError, FritzConnectionError])
async def test_set_value_error(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, side_effect: type[Exception]
) -> None:
    await setup_integration(hass, config_entry)
    mock_api.set_temperature.side_effect = side_effect("boom")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: ECO, ATTR_VALUE: 18}, blocking=True
        )


async def test_setup_auth_failure_starts_reauth(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    mock_api.get_units.side_effect = FritzAuthError
    await setup_integration(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_ERROR
    assert any(flow["context"]["source"] == "reauth" for flow in hass.config_entries.flow.async_progress())


# --- Holiday temperature ---------------------------------------------------------------------


HOLIDAY = "number.living_room_holiday_temperature"


async def set_holiday_temperature(hass: HomeAssistant, value: float) -> None:
    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: HOLIDAY, ATTR_VALUE: value}, blocking=True
    )
    await hass.async_block_till_done()


async def test_holiday_temperature_from_box(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, NOW)
    state = hass.states.get(HOLIDAY)
    assert state.state == "16.0"
    assert er.async_get(hass).async_get(HOLIDAY).entity_category == "config"


async def test_holiday_temperature_unknown(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([]), freezer, NOW)
    assert hass.states.get(HOLIDAY).state == STATE_UNKNOWN


async def test_holiday_temperature_remembered_after_holiday(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, NOW)

    box.set_holiday_periods(UID, [])  # deleted in the Fritzbox user interface: temperature gone
    await config_entry.runtime_data.schedule.async_refresh()
    await hass.async_block_till_done()

    assert box.celsius is None
    assert hass.states.get(HOLIDAY).state == "16.0"


async def test_set_holiday_temperature_keeps_periods(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    box = HolidayBox([CHRISTMAS, FEBRUARY])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, NOW)

    await set_holiday_temperature(hass, 15)

    mock_api.set_holiday_periods.assert_awaited_once_with(UID, [CHRISTMAS, FEBRUARY], 15)
    assert box.periods == [CHRISTMAS, FEBRUARY]
    assert hass.states.get(HOLIDAY).state == "15.0"


async def test_set_holiday_temperature_without_periods(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([]), freezer, NOW)

    await set_holiday_temperature(hass, 15)

    mock_api.set_holiday_periods.assert_not_awaited()
    assert hass.states.get(HOLIDAY).state == "15.0"
    assert config_entry.runtime_data.schedule.remembered_temperature(UID) == 15


@pytest.mark.parametrize(
    ("error", "key", "placeholders"),
    [
        (FritzAuthError("denied"), "holiday_missing_rights", {"thermostats": "Living room"}),
        (
            FritzConnectionError("timeout"),
            "holiday_temperature_failed",
            {"thermostat": "Living room", "error": "timeout"},
        ),
    ],
)
async def test_set_holiday_temperature_error(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    error: Exception,
    key: str,
    placeholders: dict[str, str],
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, NOW)
    mock_api.set_holiday_periods.side_effect = error

    with pytest.raises(HomeAssistantError) as excinfo:
        await set_holiday_temperature(hass, 15)

    assert excinfo.value.translation_key == key
    assert excinfo.value.translation_placeholders == placeholders
    assert hass.states.get(HOLIDAY).state == "16.0"
    assert config_entry.runtime_data.schedule.remembered_temperature(UID) == 16
