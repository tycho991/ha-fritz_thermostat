"""Shared rule cases: schedule.py must judge them like frontend/model.js (see tests/frontend)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from custom_components.fritzbox_thermostat_presets.schedule import WEEKDAYS, ScheduleError, days_to_fritz

from .conftest import FIXTURES

CASES = json.loads((FIXTURES / "schedule_rules.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=[case["name"] for case in CASES])
def test_rule_case(case: dict[str, Any]) -> None:
    days = {day: case["schedule"].get(day, []) for day in WEEKDAYS}
    if case["error"] is None:
        assert days_to_fritz(days)
        return
    with pytest.raises(ScheduleError) as err:
        days_to_fritz(days)
    assert err.value.translation_key == case["error"]["key"]
    assert err.value.placeholders.get("day") == case["error"]["day"]
