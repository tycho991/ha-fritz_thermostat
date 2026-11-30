"""Serve the Lovelace cards shipped with the integration and load them in every dashboard."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration
from homeassistant.util.hass_dict import HassKey

from .const import DOMAIN, LOGGER

URL_BASE = f"/{DOMAIN}/frontend"
# Entry modules, each defines one card; both import model.js
CARD_FILES = ("fritz-thermostat-card.js", "fritz-thermostat-dial.js")
FRONTEND_DIR = Path(__file__).parent / "frontend"

_REGISTERED: HassKey[list[str]] = HassKey(f"{DOMAIN}_frontend")


async def async_register_frontend(hass: HomeAssistant) -> None:
    """Serve ``frontend/`` and add the card modules to every page of the frontend.

    Runs once per start of Home Assistant. Without the frontend (a headless installation) there
    is nobody to show the card to.
    """
    if _REGISTERED in hass.data:
        return
    if "frontend" not in hass.config.components or hass.http is None:
        LOGGER.debug("Frontend not loaded; the card is not registered")
        return

    integration = await async_get_integration(hass, DOMAIN)
    # The cards import model.js without a version: no long caching, the browser revalidates (304)
    await hass.http.async_register_static_paths([StaticPathConfig(URL_BASE, str(FRONTEND_DIR), cache_headers=False)])
    # The version makes the browser load the new entry modules after an update
    urls = [f"{URL_BASE}/{name}?v={integration.version}" for name in CARD_FILES]
    for url in urls:
        add_extra_js_url(hass, url)
    hass.data[_REGISTERED] = urls
