"""Tests for serving and loading the Lovelace card."""

from __future__ import annotations

from collections.abc import AsyncIterator
import json
from pathlib import Path
import re
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fritzbox_thermostat_presets import frontend
from custom_components.fritzbox_thermostat_presets.const import DOMAIN

COMPONENT = Path(frontend.__file__).parent
VERSION = json.loads((COMPONENT / "manifest.json").read_text(encoding="utf-8"))["version"]


@pytest.fixture
async def fake_frontend(hass: HomeAssistant) -> AsyncIterator[tuple[AsyncMock, MagicMock]]:
    """A loaded frontend: registering static paths and add_extra_js_url are mocks."""
    assert await async_setup_component(hass, "http", {})
    hass.config.components.add("frontend")
    with (
        patch.object(hass.http, "async_register_static_paths", new_callable=AsyncMock) as register,
        patch.object(frontend, "add_extra_js_url") as add_url,
    ):
        yield register, add_url


async def test_card_is_served_and_loaded(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry, fake_frontend: tuple[AsyncMock, MagicMock]
) -> None:
    register, add_url = fake_frontend
    config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    (paths,) = register.await_args.args
    (path,) = paths
    assert path.url_path == f"/{DOMAIN}/frontend"
    assert Path(path.path) == COMPONENT / "frontend"
    # No long-term caching; the cards also import model.js with their own ?v=
    assert path.cache_headers is False
    assert [call.args for call in add_url.call_args_list] == [
        (hass, f"/{DOMAIN}/frontend/fritz-thermostat-card.js?v={VERSION}"),
        (hass, f"/{DOMAIN}/frontend/fritz-thermostat-dial.js?v={VERSION}"),
    ]
    for name in frontend.CARD_FILES:
        assert (COMPONENT / "frontend" / name).is_file()


def test_cards_import_model_with_their_version() -> None:
    """A cached model.js of an older version must not meet a newer card."""
    for name in frontend.CARD_FILES:
        source = (COMPONENT / "frontend" / name).read_text(encoding="utf-8")
        assert 'from "./model.js"' not in source
        assert "await import(new URL(`./model.js${new URL(import.meta.url).search}`, import.meta.url).href)" in source


async def test_registered_only_once(hass: HomeAssistant, fake_frontend: tuple[AsyncMock, MagicMock]) -> None:
    register, add_url = fake_frontend
    await frontend.async_register_frontend(hass)
    await frontend.async_register_frontend(hass)

    assert register.await_count == 1
    assert add_url.call_count == len(frontend.CARD_FILES)


async def test_nothing_registered_without_frontend(
    hass: HomeAssistant, mock_api: AsyncMock, config_entry: MockConfigEntry
) -> None:
    with patch.object(frontend, "add_extra_js_url") as add_url:
        config_entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(config_entry.entry_id)
        await hass.async_block_till_done()

    add_url.assert_not_called()


def test_rule_errors_of_the_card_are_translated() -> None:
    """The card shows its own rule errors with the exception texts of the integration."""
    card = (COMPONENT / "frontend" / "fritz-thermostat-card.js").read_text(encoding="utf-8")
    model = (COMPONENT / "frontend" / "model.js").read_text(encoding="utf-8")
    declared = set(re.findall(r'"(\w+)"', re.search(r"RULE_KEYS = \[(.*?)\]", card).group(1)))
    # validate() returns {key: ...}, checkWindow() {error: ...}
    used = set(re.findall(r'(?:key|error): "(\w+)"', model))
    assert used == declared
    for language in ("de", "en"):
        translations = json.loads((COMPONENT / "translations" / f"{language}.json").read_text(encoding="utf-8"))
        for key in declared:
            assert translations["exceptions"][key]["message"], (language, key)
