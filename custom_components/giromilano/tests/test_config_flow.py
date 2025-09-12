"""Test the GiroMilano ATM config flow."""
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import RESULT_TYPE_FORM, RESULT_TYPE_CREATE_ENTRY

from custom_components.giromilano.const import DOMAIN
from custom_components.giromilano.config_flow import validate_cookie


@pytest.mark.asyncio
async def test_validate_cookie():
    """Test cookie validation."""
    hass = HomeAssistant()
    
    # Test valid cookie
    with patch('custom_components.giromilano.client.GiromilanoClient.search_stops',
               return_value=["some_result"]):
        assert await validate_cookie(hass, "valid_cookie") is True
    
    # Test invalid cookie
    with patch('custom_components.giromilano.client.GiromilanoClient.search_stops',
               side_effect=Exception("Invalid cookie")):
        assert await validate_cookie(hass, "invalid_cookie") is False


@pytest.mark.asyncio
async def test_config_flow(hass: HomeAssistant):
    """Test the config flow."""
    # Initialize a config flow
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] == RESULT_TYPE_FORM
    assert result["step_id"] == "user"
    
    # Test submitting cookie
    with patch('custom_components.giromilano.config_flow.validate_cookie',
               return_value=True):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {"cookie": "test_cookie"}
        )
    
    assert result["type"] == RESULT_TYPE_FORM
    assert result["step_id"] == "search"
    
    # Test search step
    with patch('custom_components.giromilano.client.GiromilanoClient.search_stops',
               return_value=[{
                   "customerCode": "10989",
                   "description": "Test Stop",
                   "address": "Test Address",
                   "lines": ["1", "2", "3"],
                   "location": {"lat": 45.4, "lon": 9.1},
                   "municipality": "Milano",
                   "code": "12345"
               }]):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {"query": "test"}
        )
    
    assert result["type"] == RESULT_TYPE_FORM
    assert result["step_id"] == "select_stop"
    
    # Test select stop step
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"customer_code": "10989"}
    )
    
    assert result["type"] == RESULT_TYPE_FORM
    assert result["step_id"] == "options"
    
    # Test options step
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "line_whitelist": ["1", "2"],
            "create_zone": True,
            "scan_interval": 300,
            "fast_scan_interval": 30,
            "enable_update_entity": "input_boolean.enable_updates",
            "enable_fast_update_entity": "input_boolean.enable_fast_updates"
        }
    )
    
    assert result["type"] == RESULT_TYPE_CREATE_ENTRY
    assert result["title"] == "Test Stop"
    assert result["data"]["customer_code"] == "10989"
    assert result["data"]["line_whitelist"] == ["1", "2"]
    assert result["data"]["create_zone"] is True
