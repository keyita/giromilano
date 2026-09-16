"""Test the GiroMilano ATM config flow."""

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.giromilano.client import CannotConnect
from custom_components.giromilano.const import DOMAIN

SEARCH_RESULT = {
    "customerCode": "10989",
    "description": "Test Stop",
    "address": "Test Address",
    "lines": ["1", "2"],
    "location": {"lat": 45.4, "lon": 9.1},
    "municipality": "Milano",
    "code": "12345",
}

OPTIONS_INPUT = {
    "line_whitelist": ["1"],
    "create_zone": True,
    "scan_interval": 120,
    "fast_scan_interval": 30,
}

SEARCH_PATCH = "custom_components.giromilano.client.GiromilanoClient.search_stops"


async def _init_flow(hass):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


async def test_flow_starts_with_search_form(hass):
    """The flow opens straight on the search step: no token required."""
    result = await _init_flow(hass)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_cookieless_flow_creates_entry_without_cookie(hass):
    """Search -> select -> options creates an entry that stores no cookie."""
    result = await _init_flow(hass)

    with patch(SEARCH_PATCH, new=AsyncMock(return_value=[SEARCH_RESULT])):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "test"}
        )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "select_stop"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"customer_code": "10989"}
    )
    assert result["step_id"] == "options"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], OPTIONS_INPUT
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["customer_code"] == "10989"
    assert result["data"]["line_whitelist"] == ["1"]
    assert result["data"]["scan_interval"] == 120
    assert "cookie" not in result["data"]


async def test_blocked_anonymous_falls_back_to_cookie(hass):
    """A blocked anonymous search offers the cookie step, then retries."""
    result = await _init_flow(hass)

    async def search(self, query):
        assert query == "test"
        if self.cookie_token is None:
            raise CannotConnect("blocked")
        return [SEARCH_RESULT]

    with patch(SEARCH_PATCH, autospec=True, side_effect=search):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "test"}
        )
        assert result["type"] == FlowResultType.FORM
        assert result["step_id"] == "cookie"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"cookie": "test_cookie"}
        )
        assert result["step_id"] == "select_stop"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"customer_code": "10989"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], OPTIONS_INPUT
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["cookie"] == "test_cookie"


async def test_cookie_fallback_failure_shows_error(hass):
    """When even a cookie cannot get through, the form explains it."""
    result = await _init_flow(hass)

    with patch(SEARCH_PATCH, autospec=True, side_effect=CannotConnect("blocked")):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "test"}
        )
        assert result["step_id"] == "cookie"

        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"cookie": "bad_cookie"}
        )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "cookie"
    assert result["errors"] == {"base": "invalid_cookie"}


async def test_no_stops_found_returns_to_search(hass):
    """An empty result re-shows the search form with an error."""
    result = await _init_flow(hass)

    with patch(SEARCH_PATCH, new=AsyncMock(return_value=[])):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "zzz"}
        )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "no_stops_found"}


async def test_duplicate_stop_aborts(hass):
    """Configuring the same stop twice aborts with already_configured."""
    mock_entry = MockConfigEntry(domain=DOMAIN, unique_id="giromilano_10989")
    mock_entry.add_to_hass(hass)

    result = await _init_flow(hass)
    with patch(SEARCH_PATCH, new=AsyncMock(return_value=[SEARCH_RESULT])):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "test"}
        )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"customer_code": "10989"}
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow_persists_and_renews_cookie(hass):
    """Options writes go to entry.options; the cookie can be renewed."""
    mock_entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "cookie": "old_cookie",
            "customer_code": "10989",
            "description": "Test Stop",
            "code": "12345",
            "lines": ["1", "2"],
            "line_whitelist": ["1"],
            "scan_interval": 300,
            "fast_scan_interval": 30,
        },
    )
    mock_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "init"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "line_whitelist": ["2"],
            "scan_interval": 60,
            "fast_scan_interval": 20,
            "fast_mode_entity": "input_boolean.commuting",
            "cookie": "new_cookie",
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY

    # Options carry the edits; data is untouched (overlay read wins)
    assert mock_entry.options["line_whitelist"] == ["2"]
    assert mock_entry.options["cookie"] == "new_cookie"
    assert mock_entry.data["cookie"] == "old_cookie"

    from custom_components.giromilano import entry_settings

    settings = entry_settings(mock_entry)
    assert settings["scan_interval"] == 60
    assert settings["cookie"] == "new_cookie"
