"""Tests for failed writes, unreachable targets, rejected credentials and unloaded entries."""

from __future__ import annotations

import asyncio
import copy
from typing import Any
from unittest.mock import AsyncMock

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets import async_remove_config_entry_device
from custom_components.fritzbox_thermostat_presets.api import FritzAuthError, FritzConnectionError, FritzLoginError
from custom_components.fritzbox_thermostat_presets.const import DOMAIN
from custom_components.fritzbox_thermostat_presets.diagnostics import async_get_config_entry_diagnostics
from custom_components.fritzbox_thermostat_presets.schedule import WEEKDAYS

from .conftest import THERMOSTAT, UID, load_unit_config

UID2 = "12345 0000002-1"
THERMOSTAT2 = {**copy.deepcopy(THERMOSTAT), "UID": UID2, "ain": "12345 0000002", "name": "Bathroom"}
PLAN = {day: ["10:00-12:00"] for day in WEEKDAYS}


async def setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def device_of(hass: HomeAssistant, name: str) -> str:
    return er.async_get(hass).async_get(f"number.{name}_comfort_temperature").device_id


async def action(hass: HomeAssistant, service: str, data: dict[str, Any], response: bool = False) -> Any:
    return await hass.services.async_call(DOMAIN, service, data, blocking=True, return_response=response)


@pytest.mark.parametrize(
    ("entity_id", "service", "data", "write"),
    [
        ("switch.living_room_schedule_active", "switch.turn_off", {}, "set_timer"),
        ("number.living_room_holiday_temperature", "number.set_value", {"value": 15}, "set_holiday_periods"),
        (
            "sensor.living_room_schedule",
            f"{DOMAIN}.set_schedule",
            {"schedule": PLAN},
            "set_weekly_timer",
        ),
    ],
)
async def test_failed_write_is_followed_by_a_reload(
    hass: HomeAssistant,
    mock_api: AsyncMock,
    config_entry: MockConfigEntry,
    entity_id: str,
    service: str,
    data: dict[str, Any],
    write: str,
) -> None:
    """After a timeout the box may have applied the change."""
    config = load_unit_config()
    holidays = {"periods": [{"startTime": 510240, "endTime": 4320}]}
    config["interfaces"]["thermostatInterface"]["holidayPeriods"] = holidays
    mock_api.get_unit_config.side_effect = lambda uid: copy.deepcopy(config)
    await setup(hass, config_entry)
    reads_after_write: list[int] = []

    async def timeout(*args: Any) -> None:
        reads_after_write.append(mock_api.get_unit_config.await_count)
        raise FritzConnectionError("timeout")

    getattr(mock_api, write).side_effect = timeout
    domain, name = service.split(".")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(domain, name, {"entity_id": entity_id, **data}, blocking=True)
    await hass.async_block_till_done()

    assert mock_api.get_unit_config.await_count > reads_after_write[0]


@pytest.fixture
async def two_rooms(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> list[str]:
    """Living room and bathroom; then the box stops reporting the bathroom."""
    mock_api.get_units.side_effect = lambda: [THERMOSTAT, THERMOSTAT2]
    await setup(hass, config_entry)
    devices = [device_of(hass, "living_room"), device_of(hass, "bathroom")]
    mock_api.get_units.side_effect = lambda: [THERMOSTAT]
    await config_entry.runtime_data.presets.async_refresh()
    return devices


async def test_named_unreachable_thermostat_is_reported(
    hass: HomeAssistant, mock_api: AsyncMock, two_rooms: list[str]
) -> None:
    living_room, bathroom = two_rooms
    with pytest.raises(HomeAssistantError) as excinfo:
        await action(hass, "set_schedule", {"device_id": two_rooms, "schedule": PLAN})
    assert excinfo.value.translation_placeholders["errors"].startswith("Bathroom: not available")
    mock_api.set_weekly_timer.assert_awaited_once()

    result = await action(
        hass,
        "set_schedule",
        {"entity_id": "sensor.living_room_schedule", "device_id": bathroom, "schedule": PLAN},
        True,
    )
    assert list(result["previous"]) == [living_room]
    assert result["failed"][bathroom]["name"] == "Bathroom"
    result = await action(hass, "get_schedule", {"device_id": two_rooms}, True)
    assert list(result["failed"]) == [bathroom]


async def test_unreachable_thermostat_in_a_holiday_action(
    hass: HomeAssistant, mock_api: AsyncMock, two_rooms: list[str]
) -> None:
    with pytest.raises(HomeAssistantError) as excinfo:
        await action(hass, "clear_holidays", {"device_id": two_rooms})
    assert excinfo.value.translation_key == "set_holiday_failed"
    assert "Bathroom" in excinfo.value.translation_placeholders["errors"]


async def test_unreachable_thermostat_of_an_area_is_only_logged(
    hass: HomeAssistant, two_rooms: list[str], caplog: pytest.LogCaptureFixture
) -> None:
    area = ar.async_get(hass).async_create("Wohnung")
    for device_id in two_rooms:
        dr.async_get(hass).async_update_device(device_id, area_id=area.id)

    result = await action(hass, "set_schedule", {"area_id": area.id, "schedule": PLAN}, True)

    assert list(result["previous"]) == [two_rooms[0]]
    assert "failed" not in result
    assert "Skipping Bathroom" in caplog.text


async def test_rejected_credentials_are_not_called_missing_rights(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup(hass, config_entry)
    mock_api.set_weekly_timer.side_effect = mock_api.set_timer.side_effect = FritzLoginError("denied")
    mock_api.set_temperature.side_effect = FritzLoginError("denied")
    calls = [
        (DOMAIN, "set_schedule", {"entity_id": "sensor.living_room_schedule", "schedule": PLAN}),
        ("switch", "turn_off", {"entity_id": "switch.living_room_schedule_active"}),
        ("number", "set_value", {"entity_id": "number.living_room_comfort_temperature", "value": 21}),
    ]
    for domain, service, data in calls:
        with pytest.raises(HomeAssistantError) as excinfo:
            await hass.services.async_call(domain, service, data, blocking=True)
        assert excinfo.value.translation_key == "login_rejected", service


async def test_missing_rights_do_not_hide_other_errors(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    mock_api.get_units.side_effect = lambda: [THERMOSTAT, THERMOSTAT2]
    await setup(hass, config_entry)

    async def write(uid: str, entries: list) -> None:
        raise FritzAuthError("denied") if uid == UID else FritzConnectionError("timeout")

    mock_api.set_weekly_timer.side_effect = write
    devices = [device_of(hass, "living_room"), device_of(hass, "bathroom")]
    with pytest.raises(HomeAssistantError) as excinfo:
        await action(hass, "set_schedule", {"device_id": devices, "schedule": PLAN})

    assert excinfo.value.translation_key == "set_schedule_failed"
    errors = excinfo.value.translation_placeholders["errors"]
    assert "Living room: denied" in errors and "Bathroom: timeout" in errors


async def test_comfort_temperature_is_rounded(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    await setup(hass, config_entry)
    await hass.services.async_call(
        "number", "set_value", {"entity_id": "number.living_room_comfort_temperature", "value": 21.3}, blocking=True
    )
    mock_api.set_temperature.assert_awaited_once_with(UID, "comfortTemperature", 21.5)


async def test_queued_poll_does_not_bring_back_old_data(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    """A poll that waits for a running one and then fails keeps what that one has read.

    Current Home Assistant runs the refreshes of a coordinator one after another, the oldest supported
    version does not: so this calls the update the way that one does.
    """
    await setup(hass, config_entry)
    coordinator = config_entry.runtime_data.schedule
    release = asyncio.Event()
    new = {**load_unit_config(), "timer": {"timerMode": "disabled"}}
    calls = 0

    async def read(uid: str) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        if calls == 1:
            await release.wait()
            return new
        await asyncio.sleep(0.05)  # as long as a real request, so the first poll finishes meanwhile
        raise FritzConnectionError("timeout")

    async def refresh() -> None:
        coordinator.data = await coordinator._async_update_data()

    mock_api.get_unit_config.side_effect = read
    first = hass.async_create_task(refresh())
    await asyncio.sleep(0)
    second = hass.async_create_task(refresh())
    await asyncio.sleep(0)
    release.set()
    await first
    await second

    assert coordinator.data[UID]["timer"] == {"timerMode": "disabled"}


async def test_not_loaded_entry(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> None:
    mock_api.get_units.side_effect = FritzConnectionError("offline")
    await setup(hass, config_entry)
    assert config_entry.state is ConfigEntryState.SETUP_RETRY
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, "12345 0000009")}
    )

    assert not await async_remove_config_entry_device(hass, config_entry, device)
    diagnostics = await async_get_config_entry_diagnostics(hass, config_entry)
    assert list(diagnostics) == ["entry"]
    assert diagnostics["entry"]["password"] == "**REDACTED**"
