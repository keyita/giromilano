"""Test the GiroMilano ATM config flow."""

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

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


async def test_user_step_shows_cookie_form(hass):
    """The flow starts with the cookie step."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_full_flow_creates_entry(hass):
    """Cookie -> search -> select -> options creates an entry with all data."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.giromilano.config_flow.validate_cookie",
        return_value=True,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"cookie": "test_cookie"}
        )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "search"

    with patch(
        "custom_components.giromilano.client.GiromilanoClient.search_stops",
        return_value=[SEARCH_RESULT],
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "test"}
        )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "select_stop"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"customer_code": "10989"}
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "options"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "line_whitelist": ["1"],
            "create_zone": True,
            "scan_interval": 120,
            "fast_scan_interval": 30,
        },
    )

    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["customer_code"] == "10989"
    assert result["data"]["cookie"] == "test_cookie"
    assert result["data"]["line_whitelist"] == ["1"]
    assert result["data"]["create_zone"] is True
    assert result["data"]["scan_interval"] == 120


async def test_invalid_cookie_shows_error(hass):
    """A rejected cookie loops back to the cookie form with an error."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )

    with patch(
        "custom_components.giromilano.config_flow.validate_cookie",
        return_value=False,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"cookie": "bad_cookie"}
        )

    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "user"
    assert result["errors"] == {"base": "invalid_cookie"}


async def test_duplicate_stop_aborts(hass):
    """Configuring the same stop twice aborts with already_configured."""
    mock_entry = MockConfigEntry(domain=DOMAIN, unique_id="giromilano_10989")
    mock_entry.add_to_hass(hass)

    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    with patch(
        "custom_components.giromilano.config_flow.validate_cookie",
        return_value=True,
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"cookie": "test_cookie"}
        )
    with patch(
        "custom_components.giromilano.client.GiromilanoClient.search_stops",
        return_value=[SEARCH_RESULT],
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"query": "test"}
        )

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"customer_code": "10989"}
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_options_flow_persists_and_merges(hass):
    """Options writes go to entry.options and reads overlay them over data."""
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
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY

    # Options carry the edits; data is untouched (overlay read wins)
    assert mock_entry.options["line_whitelist"] == ["2"]
    assert mock_entry.options["scan_interval"] == 60
    assert mock_entry.data["scan_interval"] == 300
    assert mock_entry.data["cookie"] == "old_cookie"

    from custom_components.giromilano import entry_settings

    settings = entry_settings(mock_entry)
    assert settings["scan_interval"] == 60
    assert settings["cookie"] == "old_cookie"
