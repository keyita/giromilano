"""Serve the GiroMilano card and have the frontend load it.

The card ships inside the integration rather than under `www/`, because HACS
installs this repository as an integration and copies
`custom_components/giromilano/` only — a `www/` copy would never reach a user's
config directory, which is why the card has to register itself here instead of
asking for a manual Lovelace resource entry.
"""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import CARD_FILENAME, CARD_URL_PATH, DOMAIN, LOGGER

_CARD_PATH = Path(__file__).parent / "frontend" / CARD_FILENAME

_REGISTERED_KEY = f"{DOMAIN}_card_registered"


async def async_register_card(hass: HomeAssistant) -> None:
    """Serve the card asset and tell the frontend to load it.

    Registration is process-global and happens at most once. The static path
    adds an aiohttp route, and a duplicate registration — a second config entry,
    or the reload triggered by an options change — raises "Added route will
    never be executed". Nothing unregisters, which is fine: the asset ships with
    the integration and the URL is stable for the life of the process.

    Never raises. A card that cannot be served is not worth failing setup for.
    """
    if hass.data.get(_REGISTERED_KEY):
        return

    if hass.http is None or "frontend" not in hass.config.components:
        # No HTTP server or no frontend yet: unit tests, and bare-core installs.
        # `hass.http` is None until http.async_setup runs, and add_extra_js_url
        # needs the URL manager that frontend.async_setup creates.
        LOGGER.debug("HTTP or frontend unavailable; not registering the card")
        return

    if not _CARD_PATH.is_file():
        LOGGER.warning("Card asset missing at %s; not registering", _CARD_PATH)
        return

    hass.data[_REGISTERED_KEY] = True
    try:
        await hass.http.async_register_static_paths(
            [StaticPathConfig(CARD_URL_PATH, str(_CARD_PATH), cache_headers=True)]
        )
        integration = await async_get_integration(hass, DOMAIN)
        # The version query busts the browser cache on upgrade. The frontend
        # caches its rendered index keyed on the set of extra modules, so a page
        # reload is enough to pick up a new version — no Home Assistant restart.
        add_extra_js_url(hass, f"{CARD_URL_PATH}?v={integration.version or 'dev'}")
    except Exception:  # noqa: BLE001 - registration must never break setup
        LOGGER.warning("Could not register the GiroMilano card", exc_info=True)
