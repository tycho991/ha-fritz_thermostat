"""Tests for the get_schedule and set_schedule actions."""

from __future__ import annotations

import copy
import logging
from typing import Any
from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets.api import (
    FritzAuthError,
    FritzConnectionError,
    FritzRequestError,
)
from custom_components.fritzbox_thermostat_presets.const import DOMAIN
from custom_components.fritzbox_thermostat_presets.schedule import WEEKDAYS

from .conftest import THERMOSTAT, UID, load_unit_config

UID2 = "12345 0000002-1"
THERMOSTAT2 = {**copy.deepcopy(THERMOSTAT), "UID": UID2, "ain": "12345 0000002", "name": "Bathroom"}

PLAN = {
    "monday": ["06:00-08:00", "17:00-22:00"],
    "tuesday": ["06:00-08:00"],
    "wednesday": [],
    "thursday": [],
    "friday": ["22:00-01:00"],
    "saturday": ["08:00-23:00"],
    "sunday": [],
}
PLAN_ENTRIES = [
    {"time": 360, "temperaturePreset": "comfort"},
    {"time": 480, "temperaturePreset": "reduced"},
    {"time": 1020, "temperaturePreset": "comfort"},
    {"time": 1320, "temperaturePreset": "reduced"},
    {"time": 1800, "temperaturePreset": "comfort"},
    {"time": 1920, "temperaturePreset": "reduced"},
    {"time": 7080, "temperaturePreset": "comfort"},
    {"time": 7260, "temperaturePreset": "reduced"},
    {"time": 7680, "temperaturePreset": "comfort"},
    {"time": 8580, "temperaturePreset": "reduced"},
]


def by_time(entries: list[dict]) -> list[dict]:
    return sorted(entries, key=lambda entry: entry["time"])


class FakeBox:
    """Keeps one unit configuration per UID, like the FRITZ!Box."""

    def __init__(self, mock_api: AsyncMock) -> None:
        self.configs: dict[str, dict[str, Any]] = {}
        for uid, name in ((UID, "Living room"), (UID2, "Bathroom")):
            config = load_unit_config()
            config.update(UID=uid, name=name)
            self.configs[uid] = config
        self.configs[UID2]["timer"] = {"timerMode": "disabled", "weekly": []}
        mock_api.get_units.side_effect = lambda: [THERMOSTAT, THERMOSTAT2]
        mock_api.get_unit_config.side_effect = self.get_unit_config
        mock_api.set_weekly_timer.side_effect = self.set_weekly_timer

    async def get_unit_config(self, uid: str) -> dict[str, Any]:
        return copy.deepcopy(self.configs[uid])

    async def set_weekly_timer(self, uid: str, entries: list[dict[str, Any]]) -> None:
        self.configs[uid]["timer"] = {"timerMode": "weekly", "weekly": copy.deepcopy(entries)}


@pytest.fixture
async def box(hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry) -> FakeBox:
    fake = FakeBox(mock_api)
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    return fake


NAMES = {"12345 0000001": "living_room", "12345 0000002": "bathroom"}


def device_id(hass: HomeAssistant, ain: str) -> str:
    entry = er.async_get(hass).async_get(f"number.{NAMES[ain]}_comfort_temperature")
    assert entry is not None and entry.device_id is not None
    return entry.device_id


async def call(hass: HomeAssistant, service: str, data: dict[str, Any], response: bool = True) -> Any:
    return await hass.services.async_call(DOMAIN, service, data, blocking=True, return_response=response)


# --- Targets ---------------------------------------------------------------------------------


async def test_target_device(hass: HomeAssistant, box: FakeBox) -> None:
    living_room = device_id(hass, "12345 0000001")
    result = await call(hass, "get_schedule", {"device_id": living_room})
    assert list(result["thermostats"]) == [living_room]


async def test_target_area(hass: HomeAssistant, box: FakeBox) -> None:
    area = ar.async_get(hass).async_create("Wohnung")
    dev_reg = dr.async_get(hass)
    ids = {device_id(hass, "12345 0000001"), device_id(hass, "12345 0000002")}
    for dev_id in ids:
        dev_reg.async_update_device(dev_id, area_id=area.id)

    result = await call(hass, "get_schedule", {"area_id": area.id})
    assert set(result["thermostats"]) == ids


async def test_target_existing_entity(hass: HomeAssistant, box: FakeBox) -> None:
    result = await call(hass, "get_schedule", {"entity_id": "number.bathroom_comfort_temperature"})
    assert list(result["thermostats"]) == [device_id(hass, "12345 0000002")]


async def test_target_foreign_device(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    other_entry = MockConfigEntry(domain="other")
    other_entry.add_to_hass(hass)
    other = dr.async_get(hass).async_get_or_create(config_entry_id=other_entry.entry_id, identifiers={("other", "x")})

    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "set_schedule", {"device_id": other.id, "schedule": PLAN}, response=False)
    assert excinfo.value.translation_key == "no_thermostats"
    mock_api.set_weekly_timer.assert_not_awaited()


async def test_target_area_with_foreign_device_of_three_part_identifier(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock
) -> None:
    """Other integrations name devices with any identifiers; they are passed over."""
    area = ar.async_get(hass).async_create("Wohnung")
    dev_reg = dr.async_get(hass)
    dev_reg.async_update_device(device_id(hass, "12345 0000001"), area_id=area.id)
    other_entry = MockConfigEntry(domain="other")
    other_entry.add_to_hass(hass)
    foreign = dev_reg.async_get_or_create(
        config_entry_id=other_entry.entry_id,
        identifiers={("other", "bridge", "lamp-1")},  # type: ignore[arg-type]
    )
    dev_reg.async_update_device(foreign.id, area_id=area.id)

    result = await call(hass, "get_schedule", {"area_id": area.id})

    assert list(result["thermostats"]) == [device_id(hass, "12345 0000001")]


# --- get_schedule ----------------------------------------------------------------------------


async def test_get_schedule_response(hass: HomeAssistant, box: FakeBox) -> None:
    living_room = device_id(hass, "12345 0000001")
    result = await call(hass, "get_schedule", {"device_id": living_room})

    thermostat = result["thermostats"][living_room]
    assert thermostat["name"] == "Living room"
    assert thermostat["enabled"] is True
    assert list(thermostat["schedule"]) == list(WEEKDAYS)
    assert thermostat["schedule"]["friday"] == ["08:00-18:00"]


async def test_get_schedule_disabled_timer(hass: HomeAssistant, box: FakeBox) -> None:
    box.configs[UID]["timer"]["timerMode"] = "disabled"
    living_room = device_id(hass, "12345 0000001")
    result = await call(hass, "get_schedule", {"device_id": living_room})

    assert result["thermostats"][living_room]["enabled"] is False
    assert result["thermostats"][living_room]["schedule"]["saturday"] == ["08:00-20:00"]


async def test_get_schedule_error(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    mock_api.get_unit_config.side_effect = FritzConnectionError("unreachable")
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "get_schedule", {"device_id": device_id(hass, "12345 0000001")})
    assert excinfo.value.translation_key == "get_schedule_failed"
    assert "Living room: unreachable" in excinfo.value.translation_placeholders["errors"]


def fail_reading(box: FakeBox, failing: str) -> Any:
    async def get_unit_config(uid: str) -> dict[str, Any]:
        if uid == failing:
            raise FritzConnectionError("unreachable")
        return await box.get_unit_config(uid)

    return get_unit_config


async def test_get_schedule_one_of_several_unreadable(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    mock_api.get_unit_config.side_effect = fail_reading(box, UID2)
    living_room, bathroom = device_id(hass, "12345 0000001"), device_id(hass, "12345 0000002")

    result = await call(hass, "get_schedule", {"device_id": [living_room, bathroom]})

    assert list(result["thermostats"]) == [living_room]
    assert result["failed"] == {bathroom: {"name": "Bathroom", "error": "unreachable"}}


# --- set_schedule ----------------------------------------------------------------------------


async def test_set_schedule_writes_and_returns_previous(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry, caplog: Any
) -> None:
    living_room = device_id(hass, "12345 0000001")
    before = await call(hass, "get_schedule", {"device_id": living_room})

    with caplog.at_level(logging.INFO):
        result = await call(hass, "set_schedule", {"device_id": living_room, "schedule": PLAN})

    mock_api.set_weekly_timer.assert_awaited_once_with(UID, PLAN_ENTRIES)
    assert result == {"previous": before["thermostats"]}
    assert "Previous schedule of Living room" in caplog.text
    # Coordinator was refreshed right away
    assert config_entry.runtime_data.schedule.data[UID]["timer"]["weekly"] == PLAN_ENTRIES
    # Comfort and eco are untouched
    mock_api.set_temperature.assert_not_awaited()
    assert hass.states.get("number.living_room_comfort_temperature").state == "22.0"
    assert hass.states.get("number.living_room_eco_temperature").state == "19.0"


async def test_set_schedule_without_response(hass: HomeAssistant, box: FakeBox) -> None:
    result = await call(
        hass, "set_schedule", {"device_id": device_id(hass, "12345 0000001"), "schedule": PLAN}, response=False
    )
    assert result is None
    assert box.configs[UID]["timer"]["weekly"] == PLAN_ENTRIES


async def test_set_schedule_enables_disabled_timer(hass: HomeAssistant, box: FakeBox) -> None:
    bathroom = device_id(hass, "12345 0000002")
    result = await call(hass, "set_schedule", {"device_id": bathroom, "schedule": PLAN})

    assert result["previous"][bathroom]["enabled"] is False
    after = await call(hass, "get_schedule", {"device_id": bathroom})
    assert after["thermostats"][bathroom]["enabled"] is True
    assert after["thermostats"][bathroom]["schedule"]["friday"] == ["22:00-24:00"]
    assert after["thermostats"][bathroom]["schedule"]["saturday"] == ["00:00-01:00", "08:00-23:00"]


async def test_copy_schedule_to_other_thermostat(hass: HomeAssistant, box: FakeBox) -> None:
    living_room = device_id(hass, "12345 0000001")
    bathroom = device_id(hass, "12345 0000002")

    source = await call(hass, "get_schedule", {"device_id": living_room})
    await call(
        hass, "set_schedule", {"device_id": bathroom, "schedule": source["thermostats"][living_room]["schedule"]}
    )

    # The Fritzbox returns the list unsorted, days_to_fritz writes it sorted
    assert by_time(box.configs[UID2]["timer"]["weekly"]) == by_time(box.configs[UID]["timer"]["weekly"])


async def test_restore_previous_schedule(hass: HomeAssistant, box: FakeBox) -> None:
    living_room = device_id(hass, "12345 0000001")
    original = copy.deepcopy(box.configs[UID]["timer"])

    result = await call(hass, "set_schedule", {"device_id": living_room, "schedule": PLAN})
    await call(
        hass, "set_schedule", {"device_id": living_room, "schedule": result["previous"][living_room]["schedule"]}
    )

    assert box.configs[UID]["timer"] == {**original, "weekly": by_time(original["weekly"])}


@pytest.mark.parametrize(
    ("schedule", "key"),
    [
        ({**PLAN, "monday": ["06:10-08:00"]}, "not_on_grid"),
        ({day: windows for day, windows in PLAN.items() if day != "sunday"}, "missing_day"),
        ({**PLAN, "monday": ["06:00-09:00", "08:00-10:00"]}, "overlapping_windows"),
        ({day: [] for day in WEEKDAYS}, "no_comfort"),
        ("monday 06:00-08:00", "invalid_schedule"),
    ],
)
async def test_set_schedule_validation_sends_nothing(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, schedule: Any, key: str
) -> None:
    calls_before = mock_api.get_unit_config.await_count
    with pytest.raises(ServiceValidationError) as excinfo:
        await call(hass, "set_schedule", {"device_id": device_id(hass, "12345 0000001"), "schedule": schedule})

    assert excinfo.value.translation_key == key
    assert mock_api.get_unit_config.await_count == calls_before
    mock_api.set_weekly_timer.assert_not_awaited()


async def test_set_schedule_rejected_by_box(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    mock_api.set_weekly_timer.side_effect = FritzRequestError(
        "PUT", "configuration/units/x", 400, '{"errors":["invalid timer"]}'
    )
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "set_schedule", {"device_id": device_id(hass, "12345 0000001"), "schedule": PLAN})

    assert excinfo.value.translation_key == "set_schedule_failed"
    assert excinfo.value.translation_placeholders["errors"] == "Living room: HTTP 400: invalid timer"


async def test_set_schedule_missing_rights(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    mock_api.set_weekly_timer.side_effect = FritzAuthError("denied")
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "set_schedule", {"device_id": device_id(hass, "12345 0000001"), "schedule": PLAN})

    assert excinfo.value.translation_key == "schedule_missing_rights"
    assert excinfo.value.translation_placeholders == {"thermostats": "Living room"}


async def test_set_schedule_partial_failure(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    original_bathroom = copy.deepcopy(box.configs[UID2]["timer"])

    async def fail_for_bathroom(uid: str, entries: list[dict[str, Any]]) -> None:
        if uid == UID2:
            raise FritzRequestError("PUT", "configuration/units/x", 400, "nope")
        await box.set_weekly_timer(uid, entries)

    mock_api.set_weekly_timer.side_effect = fail_for_bathroom
    targets = [device_id(hass, "12345 0000001"), device_id(hass, "12345 0000002")]
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "set_schedule", {"device_id": targets, "schedule": PLAN}, response=False)

    assert excinfo.value.translation_placeholders["errors"] == "Bathroom: HTTP 400: nope"
    assert box.configs[UID]["timer"]["weekly"] == PLAN_ENTRIES
    assert box.configs[UID2]["timer"] == original_bathroom
    # The successful write is refreshed even though the action failed
    assert config_entry.runtime_data.schedule.data[UID]["timer"]["weekly"] == PLAN_ENTRIES


async def test_set_schedule_partial_failure_returns_backup(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock
) -> None:
    async def fail_for_bathroom(uid: str, entries: list[dict[str, Any]]) -> None:
        if uid == UID2:
            raise FritzRequestError("PUT", "configuration/units/x", 400, "nope")
        await box.set_weekly_timer(uid, entries)

    mock_api.set_weekly_timer.side_effect = fail_for_bathroom
    living_room, bathroom = device_id(hass, "12345 0000001"), device_id(hass, "12345 0000002")
    before = (await call(hass, "get_schedule", {"device_id": living_room}))["thermostats"][living_room]

    result = await call(hass, "set_schedule", {"device_id": [living_room, bathroom], "schedule": PLAN})

    assert result["previous"] == {living_room: before}
    failed = result["failed"][bathroom]
    assert (failed["name"], failed["error"]) == ("Bathroom", "HTTP 400: nope")
    assert box.configs[UID]["timer"]["weekly"] == PLAN_ENTRIES


async def test_set_schedule_unreadable_response_of_one_target(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    """HTML instead of JSON (a connection error of the client) for the first target: the second is written."""

    async def html_for_living_room(uid: str) -> dict[str, Any]:
        if uid == UID:
            raise FritzConnectionError("GET configuration/units/x returned no JSON (HTTP 200)")
        return await box.get_unit_config(uid)

    mock_api.get_unit_config.side_effect = html_for_living_room
    targets = [device_id(hass, "12345 0000001"), device_id(hass, "12345 0000002")]
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "set_schedule", {"device_id": targets, "schedule": PLAN}, response=False)

    assert excinfo.value.translation_key == "set_schedule_failed"
    assert excinfo.value.translation_placeholders["errors"].startswith("Living room: ")
    assert box.configs[UID2]["timer"]["weekly"] == PLAN_ENTRIES
    assert box.configs[UID]["timer"]["weekly"] != PLAN_ENTRIES


async def test_set_schedule_skips_unreadable_thermostat(hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock) -> None:
    mock_api.get_unit_config.side_effect = FritzConnectionError("unreachable")
    with pytest.raises(HomeAssistantError) as excinfo:
        await call(hass, "set_schedule", {"device_id": device_id(hass, "12345 0000001"), "schedule": PLAN})

    assert excinfo.value.translation_key == "set_schedule_failed"
    mock_api.set_weekly_timer.assert_not_awaited()


async def test_timeout_after_the_box_applied_the_plan_keeps_the_backup(
    hass: HomeAssistant, box: FakeBox, mock_api: AsyncMock, caplog: pytest.LogCaptureFixture
) -> None:
    async def lose_answer_for_living_room(uid: str, entries: list[dict[str, Any]]) -> None:
        await box.set_weekly_timer(uid, entries)
        if uid == UID:
            raise FritzConnectionError("timeout")

    mock_api.set_weekly_timer.side_effect = lose_answer_for_living_room
    living_room, bathroom = device_id(hass, "12345 0000001"), device_id(hass, "12345 0000002")
    before = (await call(hass, "get_schedule", {"device_id": living_room}))["thermostats"][living_room]

    result = await call(hass, "set_schedule", {"device_id": [living_room, bathroom], "schedule": PLAN})

    assert list(result["previous"]) == [bathroom]
    assert result["failed"][living_room] == {"name": "Living room", "error": "timeout", "previous": before}
    warnings = [record.getMessage() for record in caplog.records if record.levelno == logging.WARNING]
    assert any(str(before) in message for message in warnings)
