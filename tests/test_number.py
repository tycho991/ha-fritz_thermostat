"""Tests for the number entities."""

import copy
from datetime import timedelta
import logging
from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.number import ATTR_VALUE, DOMAIN as NUMBER_DOMAIN, SERVICE_SET_VALUE
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, STATE_UNAVAILABLE, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.api import (
    FritzAuthError,
    FritzConnectionError,
    FritzRequestError,
)

from .conftest import THERMOSTAT, UID
from .test_schedule_coordinator import CHRISTMAS, FEBRUARY, HolidayBox, berlin, setup_holiday_box

NOW = berlin(2026, 11, 29, 14)

COMFORT = "number.living_room_comfort_temperature"
ECO = "number.living_room_eco_temperature"
HOLIDAY_ACTIVE = "binary_sensor.living_room_holiday_active"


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


async def test_two_changes_in_a_row_show_the_stored_values_at_once(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    """The box keeps what was written; the entity shows it as soon as the call returns (no 10 s throttle)."""
    await setup_integration(hass, config_entry)
    stored = {"comfortTemperature": 22.0, "reducedTemperature": 18.0}

    async def set_temperature(uid: str, key: str, celsius: float) -> None:
        stored[key] = celsius

    def units() -> list[dict]:
        thermostat = copy.deepcopy(THERMOSTAT)
        for key, celsius in stored.items():
            thermostat["interfaces"]["thermostatInterface"][key] = {"mode": "temperature", "celsius": celsius}
        return [thermostat]

    mock_api.set_temperature.side_effect = set_temperature
    mock_api.get_units.side_effect = units

    for entity, value in ((COMFORT, 21.0), (ECO, 17.0)):
        await hass.services.async_call(
            NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: entity, ATTR_VALUE: value}, blocking=True
        )
        assert float(hass.states.get(entity).state) == value

    assert float(hass.states.get(COMFORT).state) == 21.0


async def test_values_expire_after_ten_minutes_without_answer(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_integration(hass, config_entry)
    presets = config_entry.runtime_data.presets
    mock_api.get_units.side_effect = FritzConnectionError("box is off")

    freezer.tick(timedelta(minutes=5))
    await presets.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(COMFORT).state == "22.0"
    assert hass.states.get(HOLIDAY_ACTIVE).state != STATE_UNAVAILABLE

    freezer.tick(timedelta(minutes=5, seconds=1))
    await presets.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(COMFORT).state == STATE_UNAVAILABLE
    assert hass.states.get(ECO).state == STATE_UNAVAILABLE
    assert hass.states.get(HOLIDAY_ACTIVE).state == STATE_UNAVAILABLE

    mock_api.get_units.side_effect = lambda: [THERMOSTAT]
    await presets.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(COMFORT).state == "22.0"
    assert hass.states.get(HOLIDAY_ACTIVE).state != STATE_UNAVAILABLE


async def test_outage_of_the_overview_is_logged_once(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    caplog: pytest.LogCaptureFixture,
) -> None:
    await setup_integration(hass, config_entry)
    presets = config_entry.runtime_data.presets
    caplog.clear()
    caplog.set_level(logging.DEBUG)

    mock_api.get_units.side_effect = FritzConnectionError("box is off")
    for _ in range(5):
        freezer.tick(timedelta(minutes=1))
        await presets.async_refresh()
    mock_api.get_units.side_effect = lambda: [THERMOSTAT]
    await presets.async_refresh()

    warnings = [r for r in caplog.records if r.levelno >= logging.WARNING]
    recoveries = [r for r in caplog.records if r.levelno == logging.INFO and "reachable again" in r.getMessage()]
    assert len(warnings) == 1
    assert "box is off" in warnings[0].getMessage()
    assert len(recoveries) == 1


async def test_the_limit_counts_from_the_last_success_not_from_the_failures(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_integration(hass, config_entry)
    presets = config_entry.runtime_data.presets

    # A success in between restarts the time
    mock_api.get_units.side_effect = FritzConnectionError("blip")
    freezer.tick(timedelta(minutes=8))
    await presets.async_refresh()
    mock_api.get_units.side_effect = lambda: [THERMOSTAT]
    await presets.async_refresh()
    mock_api.get_units.side_effect = FritzConnectionError("blip")
    freezer.tick(timedelta(minutes=8))
    await presets.async_refresh()
    await hass.async_block_till_done()

    assert hass.states.get(COMFORT).state == "22.0"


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


async def test_set_holiday_temperature_after_periods_were_deleted_on_the_box(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, NOW)
    box.set_holiday_periods(UID, [])  # deleted in the Fritzbox user interface, not polled yet

    await set_holiday_temperature(hass, 18)

    assert hass.states.get(HOLIDAY).state == "18.0"


@pytest.mark.parametrize("periods", [[], [CHRISTMAS]])
async def test_set_holiday_temperature_rounds_to_the_step(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    periods: list[dict[str, int]],
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox(periods), freezer, NOW)

    await set_holiday_temperature(hass, 16.3)

    assert hass.states.get(HOLIDAY).state == "16.5"
    assert config_entry.runtime_data.schedule.remembered_temperature(UID) == 16.5
    if periods:
        mock_api.set_holiday_periods.assert_awaited_once_with(UID, periods, 16.5)


async def test_remembered_temperature_of_an_older_version_is_rounded(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([]), freezer, NOW)
    schedule = config_entry.runtime_data.schedule
    await schedule.async_remember_holidays(UID, temperature=16.3)

    assert schedule.remembered_temperature(UID) == 16.5


async def test_set_value_error_shortens_the_answer_of_the_box(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_integration(hass, config_entry)
    mock_api.set_temperature.side_effect = FritzRequestError("PUT", "configuration/units/x", 400, "x" * 1000)

    with pytest.raises(HomeAssistantError) as excinfo:
        await hass.services.async_call(
            NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: ECO, ATTR_VALUE: 18}, blocking=True
        )

    assert excinfo.value.translation_placeholders == {"error": "HTTP 400: " + "x" * 300 + "…"}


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
