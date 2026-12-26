"""Tests for the switch that activates the weekly schedule."""

from __future__ import annotations

import asyncio
import copy
from typing import Any
from unittest.mock import AsyncMock

from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import ATTR_ENTITY_ID, SERVICE_TURN_OFF, SERVICE_TURN_ON, STATE_OFF, STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzRequestError
from custom_components.fritzbox_thermostat_presets.const import DOMAIN
from custom_components.fritzbox_thermostat_presets.schedule import WEEKDAYS

from .conftest import UID, load_unit_config

SWITCH = "switch.living_room_schedule_active"
SENSOR = "sensor.living_room_schedule"
WEEKLY = [{"time": 360, "temperaturePreset": "comfort"}, {"time": 480, "temperaturePreset": "reduced"}]
SCHEDULE = {day: ["06:00-08:00"] if day == "monday" else [] for day in WEEKDAYS}


class FakeBox:
    """Timer of one thermostat; drops the list on disabled without list if ``drop_list`` is set."""

    def __init__(self, mode: str = "weekly", weekly: list | None = WEEKLY, drop_list: bool = False) -> None:
        self.timer: dict[str, Any] = {"timerMode": mode}
        if weekly is not None:
            self.timer["weekly"] = copy.deepcopy(weekly)
        self.drop_list = drop_list

    def get_unit_config(self, uid: str) -> dict[str, Any]:
        return {**load_unit_config(), "timer": copy.deepcopy(self.timer)}

    def set_timer(self, uid: str, mode: str, entries: list | None = None) -> None:
        self.timer["timerMode"] = mode
        if entries is not None:
            self.timer["weekly"] = copy.deepcopy(entries)
        elif self.drop_list:
            self.timer.pop("weekly", None)


async def setup_box(hass: HomeAssistant, mock_api: AsyncMock, entry: MockConfigEntry, box: FakeBox) -> None:
    mock_api.get_unit_config.side_effect = box.get_unit_config
    mock_api.set_timer.side_effect = box.set_timer
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def switch(hass: HomeAssistant, service: str) -> None:
    await hass.services.async_call(SWITCH_DOMAIN, service, {ATTR_ENTITY_ID: SWITCH}, blocking=True)
    await hass.async_block_till_done()


@pytest.mark.parametrize(("mode", "state"), [("weekly", STATE_ON), ("disabled", STATE_OFF)])
async def test_state_from_timer_mode(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    mode: str,
    state: str,
) -> None:
    await setup_box(hass, mock_api, config_entry, FakeBox(mode))

    assert hass.states.get(SWITCH).state == state
    entry = entity_registry.async_get(SWITCH)
    assert entry.unique_id == f"{UID}_schedule_enabled"
    assert entry.entity_category == "config"


async def test_turn_off_sends_disabled_with_list(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_box(hass, mock_api, config_entry, FakeBox())
    calls = mock_api.get_unit_config.await_count

    await switch(hass, SERVICE_TURN_OFF)

    mock_api.set_timer.assert_awaited_once_with(UID, "disabled", WEEKLY)
    # Live read before writing, refresh afterwards
    assert mock_api.get_unit_config.await_count == calls + 2
    assert hass.states.get(SWITCH).state == STATE_OFF
    assert hass.states.get(SENSOR).state == "off"
    assert hass.states.get(SENSOR).attributes["schedule"] == SCHEDULE
    mock_api.set_temperature.assert_not_awaited()


async def test_turn_off_without_valid_list(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_box(hass, mock_api, config_entry, FakeBox(weekly=[]))

    await switch(hass, SERVICE_TURN_OFF)

    mock_api.set_timer.assert_awaited_once_with(UID, "disabled", None)
    assert hass.states.get(SWITCH).state == STATE_OFF


async def test_turn_on_with_list_of_the_box(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_box(hass, mock_api, config_entry, FakeBox("disabled"))

    await switch(hass, SERVICE_TURN_ON)

    mock_api.set_timer.assert_awaited_once_with(UID, "weekly", WEEKLY)
    assert hass.states.get(SWITCH).state == STATE_ON
    assert hass.states.get(SENSOR).state in ("comfort", "eco")
    mock_api.set_temperature.assert_not_awaited()


async def test_turn_on_restores_remembered_schedule(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    """The box drops the list when disabled: switching on writes the remembered schedule back."""
    box = FakeBox(drop_list=True)
    await setup_box(hass, mock_api, config_entry, box)

    # Disabled elsewhere without a list, e.g. in the Fritzbox user interface
    box.set_timer(UID, "disabled")
    await config_entry.runtime_data.schedule.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(SENSOR).attributes["schedule"] is None

    await switch(hass, SERVICE_TURN_ON)

    mock_api.set_timer.assert_awaited_once_with(UID, "weekly", WEEKLY)
    assert hass.states.get(SWITCH).state == STATE_ON
    assert hass.states.get(SENSOR).attributes["schedule"] == SCHEDULE


async def test_off_and_on_again_when_box_drops_list(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    box = FakeBox(drop_list=True)
    await setup_box(hass, mock_api, config_entry, box)

    # A box that ignores the list sent with disabled
    mock_api.set_timer.side_effect = lambda uid, mode, entries=None: box.set_timer(
        uid, mode, entries if mode == "weekly" else None
    )
    await switch(hass, SERVICE_TURN_OFF)
    assert "weekly" not in box.timer

    await switch(hass, SERVICE_TURN_ON)
    assert box.timer == {"timerMode": "weekly", "weekly": WEEKLY}


# --- Errors ----------------------------------------------------------------------------------


async def test_turn_on_without_known_schedule(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup_box(hass, mock_api, config_entry, FakeBox("disabled", weekly=None))

    with pytest.raises(ServiceValidationError) as excinfo:
        await switch(hass, SERVICE_TURN_ON)

    assert excinfo.value.translation_key == "no_known_schedule"
    assert excinfo.value.translation_placeholders == {"thermostat": "Living room"}
    mock_api.set_timer.assert_not_awaited()
    assert hass.states.get(SWITCH).state == STATE_OFF


@pytest.mark.parametrize("service", [SERVICE_TURN_OFF, SERVICE_TURN_ON])
async def test_missing_rights(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, service: str
) -> None:
    mode = "weekly" if service == SERVICE_TURN_OFF else "disabled"
    await setup_box(hass, mock_api, config_entry, FakeBox(mode))
    state = hass.states.get(SWITCH).state
    mock_api.set_timer.side_effect = FritzAuthError("denied")

    with pytest.raises(HomeAssistantError) as excinfo:
        await switch(hass, service)

    assert excinfo.value.translation_key == "schedule_missing_rights"
    assert excinfo.value.translation_placeholders == {"thermostats": "Living room"}
    assert hass.states.get(SWITCH).state == state


async def test_box_rejects(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> None:
    await setup_box(hass, mock_api, config_entry, FakeBox())
    body = '{"errors":[{"code":2004,"field":"timer->timerMode","message":"invalid timer"}]}'
    mock_api.set_timer.side_effect = FritzRequestError("PUT", "configuration/units/x", 400, body)

    with pytest.raises(HomeAssistantError) as excinfo:
        await switch(hass, SERVICE_TURN_OFF)

    assert excinfo.value.translation_key == "switch_schedule_failed"
    assert excinfo.value.translation_placeholders == {
        "thermostat": "Living room",
        "error": "HTTP 400: invalid timer (timer->timerMode)",
    }
    assert hass.states.get(SWITCH).state == STATE_ON


async def test_set_schedule_during_switching_is_not_overwritten(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, entity_registry: er.EntityRegistry
) -> None:
    """set_schedule waits until the switch has written back the list it read."""
    box = FakeBox("disabled")
    await setup_box(hass, mock_api, config_entry, box)
    reading, release = asyncio.Event(), asyncio.Event()

    async def slow_read(uid: str) -> dict[str, Any]:
        config = box.get_unit_config(uid)
        if not reading.is_set():
            reading.set()
            await release.wait()
        return config

    mock_api.get_unit_config.side_effect = slow_read
    mock_api.set_weekly_timer.side_effect = lambda uid, entries: box.set_timer(uid, "weekly", entries)
    turn_on = hass.async_create_task(switch(hass, SERVICE_TURN_ON))
    await reading.wait()
    plan = {day: ["10:00-12:00"] if day == "tuesday" else [] for day in WEEKDAYS}
    device_id = entity_registry.async_get(SWITCH).device_id
    write = hass.async_create_task(
        hass.services.async_call(DOMAIN, "set_schedule", {"device_id": device_id, "schedule": plan}, blocking=True)
    )
    for _ in range(20):
        await asyncio.sleep(0)
    release.set()
    await turn_on
    await write

    assert box.timer["weekly"] == [
        {"time": 2040, "temperaturePreset": "comfort"},
        {"time": 2160, "temperaturePreset": "reduced"},
    ]
