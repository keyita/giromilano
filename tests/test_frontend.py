"""The card registration contract.

The `hass_frontend` wheel is not installed in the test environment, so the
frontend component cannot be set up here. `async_register_card` is therefore
driven directly, against a stubbed HTTP object and a real UrlManager.
"""

import re
from unittest.mock import AsyncMock, MagicMock

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL, UrlManager
from homeassistant.components.http import StaticPathConfig

from custom_components.giromilano.const import CARD_URL_PATH, MORE_INFO_ELEMENT
from custom_components.giromilano.frontend import _CARD_PATH, async_register_card

REGISTERED_KEY = "giromilano_card_registered"


def _ready(hass, *, register=None):
    """Give hass the minimum a real instance would have when the card registers."""
    hass.http = MagicMock(
        async_register_static_paths=register or AsyncMock(return_value=None)
    )
    hass.data[DATA_EXTRA_MODULE_URL] = UrlManager(lambda *_: None, [])
    hass.config.components.add("frontend")
    return hass.data[DATA_EXTRA_MODULE_URL]


async def test_registration_is_skipped_without_http_and_frontend(hass):
    """The bare test hass has no HTTP server: setup must not even try.

    This is the guard that keeps every other test in this suite working.
    """
    await async_register_card(hass)

    assert REGISTERED_KEY not in hass.data


async def test_registration_happens_once_and_is_version_busted(hass):
    """A second entry, or an options reload, must not duplicate the route."""
    urls = _ready(hass)

    await async_register_card(hass)
    await async_register_card(hass)

    calls = hass.http.async_register_static_paths.call_args_list
    assert len(calls) == 1

    (static_path,) = calls[0].args[0]
    assert isinstance(static_path, StaticPathConfig)
    assert static_path.url_path == CARD_URL_PATH
    assert static_path.path == str(_CARD_PATH)

    assert len(urls.urls) == 1
    assert re.fullmatch(rf"{re.escape(CARD_URL_PATH)}\?v=.+", next(iter(urls.urls)))


async def test_registration_survives_a_broken_static_path(hass, caplog):
    """A card that cannot be served must not take the integration down."""
    _ready(
        hass,
        register=AsyncMock(side_effect=RuntimeError("Added route will never be executed")),
    )

    await async_register_card(hass)

    assert hass.data[REGISTERED_KEY] is True
    assert "Could not register the GiroMilano card" in caplog.text


def test_shipped_asset_defines_both_elements():
    """Catches a moved asset, a wrong path, or an unguarded redefinition."""
    assert _CARD_PATH.is_file()
    source = _CARD_PATH.read_text(encoding="utf-8")

    assert 'const CARD_TAG = "giromilano-card"' in source
    assert "customElements.define(CARD_TAG, GiroMilanoCard)" in source
    assert "customElements.define(MORE_INFO_TAG, GiroMilanoMoreInfo)" in source
    # Repeated loads (a stale manual resource, a module re-import) must be safe.
    assert "if (!customElements.get(CARD_TAG))" in source
    assert "if (!customElements.get(MORE_INFO_TAG))" in source


def test_asset_defines_the_element_the_entities_advertise():
    """sensor.py names this tag in an attribute; the asset must define it."""
    source = _CARD_PATH.read_text(encoding="utf-8")

    assert f'const MORE_INFO_TAG = "{MORE_INFO_ELEMENT}"' in source


def test_unavailable_notice_names_the_pause_and_keeps_a_refresh():
    """The unavailable branch must distinguish a pause from an outage.

    Both states look the same from the stop entity alone — its attributes are
    gone by then — so the notice has to say which it is, from the diagnostics
    that keep reporting, and it has to keep offering the forced read that works
    while polling is off.
    """
    source = _CARD_PATH.read_text(encoding="utf-8")

    # The lookups go through the device registry, by original name, the way
    # binary_sensor.py and sensor.py register them.
    assert 'const POLLING_ACTIVE_NAME = "Polling active"' in source
    assert 'const LAST_UPDATE_NAME = "Last update"' in source
    assert "findDeviceEntity" in source
    # A paused stop is named as such, with the window that holds it back.
    assert "outside the" in source
    assert "Polling is switched off for this stop" in source
    # The failing-API branch names the age of what it still has.
    assert "No recent data" in source
    # And both keep the one control that still works while paused.
    assert '"Refresh now"' in source
    assert '"update_entity"' in source


def test_cadence_line_names_a_paused_stop():
    """No armed interval renders as a pause, not as a missing line."""
    source = _CARD_PATH.read_text(encoding="utf-8")

    assert '"polling paused"' in source


def test_line_rows_lead_with_the_destination():
    """A line row reads where the vehicle is going, falling back to the label."""
    source = _CARD_PATH.read_text(encoding="utf-8")

    assert "line.destination || line.line_description" in source


def test_timetable_link_validates_the_url_scheme():
    """BookletUrl is API-supplied: only a validated https link becomes an href.

    A hostile value ("javascript:...") must fail the scheme check and leave
    the anchor out of the row entirely, rather than render clickable.
    """
    source = _CARD_PATH.read_text(encoding="utf-8")

    assert "const timetable = httpsUrl(line.timetable_url)" in source
    assert 'protocol === "https:"' in source
    assert "link.href = timetable;" in source
    # The raw API value is never assigned straight to the href.
    assert "link.href = line.timetable_url" not in source
