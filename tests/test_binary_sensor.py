"""Tests for the binary sensor "Holiday active"."""

from __future__ import annotations

import copy
from datetime import timedelta
from typing import Any
from unittest.mock import AsyncMock

from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import STATE_OFF, STATE_ON, STATE_UNKNOWN
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.api import FritzConnectionError

from .conftest import THERMOSTAT, UID
from .test_schedule_coordinator import CHRISTMAS, FEBRUARY, HolidayBox, berlin, setup_holiday_box

SENSOR = "binary_sensor.living_room_holiday_active"
COMFORT = "number.living_room_comfort_temperature"


def overview(active: bool | None) -> dict[str, Any]:
    unit = copy.deepcopy(THERMOSTAT)
    if active is not None:
        unit["interfaces"]["thermostatInterface"]["isHolidayActive"] = active
    return unit


@pytest.mark.parametrize(("active", "state"), [(True, STATE_ON), (False, STATE_OFF), (None, STATE_UNKNOWN)])
async def test_state_from_overview(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    freezer: FrozenDateTimeFactory,
    active: bool | None,
    state: str,
) -> None:
    mock_api.get_units.side_effect = lambda: [overview(active)]
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([]), freezer, berlin(2026, 11, 29, 14))
    assert hass.states.get(SENSOR).state == state


async def test_attributes(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    mock_api.get_units.side_effect = lambda: [overview(False)]
    box = HolidayBox([FEBRUARY, CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 11, 29, 14))

    attributes = hass.states.get(SENSOR).attributes
    assert attributes["periods"] == [
        {"start": "2026-12-20T08:00:00+01:00", "end": "2027-01-04T00:00:00+01:00"},
        {"start": "2027-02-10T00:00:00+01:00", "end": "2027-02-13T00:00:00+01:00"},
    ]
    assert attributes["temperature"] == 16


async def test_no_periods(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([]), freezer, berlin(2026, 11, 29, 14))

    attributes = hass.states.get(SENSOR).attributes
    assert attributes["periods"] == []
    assert attributes["temperature"] is None


async def test_state_follows_overview_poll(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    mock_api.get_units.side_effect = lambda: [overview(False)]
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([CHRISTMAS]), freezer, berlin(2026, 12, 20, 7))
    assert hass.states.get(SENSOR).state == STATE_OFF

    # The holiday begins: the box reports it with the next poll of the overview
    mock_api.get_units.side_effect = lambda: [overview(True)]
    await config_entry.runtime_data.presets.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR).state == STATE_ON


async def test_attributes_follow_unit_configuration(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    box = HolidayBox([])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 11, 29, 14))

    box.periods, box.celsius = [CHRISTMAS], 15
    await config_entry.runtime_data.schedule.async_refresh()
    await hass.async_block_till_done()

    attributes = hass.states.get(SENSOR).attributes
    assert len(attributes["periods"]) == 1
    assert attributes["temperature"] == 15


async def test_same_device_and_not_recorded(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup_holiday_box(hass, mock_api, config_entry, HolidayBox([]), freezer, berlin(2026, 11, 29, 14))

    sensor = entity_registry.async_get(SENSOR)
    assert sensor.unique_id == f"{UID}_holiday_active"
    assert sensor.device_id == entity_registry.async_get(COMFORT).device_id
    entity = hass.data["entity_components"]["binary_sensor"].get_entity(SENSOR)
    assert "periods" in entity._unrecorded_attributes


async def test_attributes_unknown_when_not_readable(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    mock_api.get_units.side_effect = lambda: [overview(False)]
    box = HolidayBox([CHRISTMAS])
    await setup_holiday_box(hass, mock_api, config_entry, box, freezer, berlin(2026, 11, 29, 14))

    mock_api.get_unit_config.side_effect = FritzConnectionError("unreachable")
    freezer.tick(timedelta(minutes=26))
    await config_entry.runtime_data.schedule.async_refresh()
    await hass.async_block_till_done()

    attributes = hass.states.get(SENSOR).attributes
    assert attributes["periods"] is None
    assert attributes["temperature"] is None
