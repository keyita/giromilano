"""Config flow for GiroMilano ATM integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.exceptions import HomeAssistantError
import homeassistant.helpers.config_validation as cv

from .const import (
    CONF_COOKIE,
    CONF_CREATE_ZONE,
    CONF_ENABLE_FAST_UPDATE_ENTITY,
    CONF_ENABLE_UPDATE_ENTITY,
    CONF_FAST_SCAN_INTERVAL,
    CONF_LINE_WHITELIST,
    CONF_SCAN_INTERVAL,
    CONF_STOP_ADDRESS,
    CONF_STOP_CODE,
    CONF_STOP_CUSTOMER_CODE,
    CONF_STOP_DESCRIPTION,
    CONF_STOP_LINES,
    DEFAULT_FAST_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .client import GiromilanoClient

_LOGGER = logging.getLogger(__name__)


async def validate_cookie(hass: HomeAssistant, cookie: str) -> bool:
    """Validate the cookie by making a test API call."""
    client = GiromilanoClient(hass, cookie)
    try:
        await client.search_stops("test")
        await client.close()
        return True
    except Exception as error:
        _LOGGER.error("Cookie validation failed: %s", error)
        await client.close()
        return False


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for GiroMilano ATM."""

    VERSION = 1
    
    def __init__(self) -> None:
        """Initialize the config flow."""
        self.cookie: str | None = None
        self.stops: list | None = None
        self.selected_stop: dict | None = None

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step of the config flow."""
        errors = {}
        
        if user_input is not None:
            cookie = user_input[CONF_COOKIE]
            valid = await validate_cookie(self.hass, cookie)
            
            if valid:
                self.cookie = cookie
                return await self.async_step_search()
            else:
                errors["base"] = "invalid_cookie"
        
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_COOKIE): str,
            }),
            errors=errors,
        )

    async def async_step_search(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the search step of the config flow."""
        errors = {}
        
        if user_input is not None:
            search_query = user_input["query"]
            client = GiromilanoClient(self.hass, self.cookie)
            
            try:
                self.stops = await client.search_stops(search_query)
                await client.close()
                
                if not self.stops:
                    errors["base"] = "no_stops_found"
                else:
                    return await self.async_step_select_stop()
            except Exception as error:
                _LOGGER.error("Error searching for stops: %s", error)
                errors["base"] = "search_error"
                await client.close()
        
        return self.async_show_form(
            step_id="search",
            data_schema=vol.Schema({
                vol.Required("query"): str,
            }),
            errors=errors,
        )

    async def async_step_select_stop(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the stop selection step of the config flow."""
        errors = {}
        
        if user_input is not None:
            selected_code = user_input[CONF_STOP_CUSTOMER_CODE]
            
            # Find the selected stop
            for stop in self.stops:
                if stop["customerCode"] == selected_code:
                    self.selected_stop = stop
                    break
            
            if self.selected_stop:
                return await self.async_step_options()
            else:
                errors["base"] = "invalid_stop"
        
        # Prepare stop options for selection
        stop_options = {}
        for stop in self.stops:
            # Format lines into a readable string
            lines = ", ".join(stop.get("lines", []))
            label = f"{stop['description']} - {stop['address']} - [{stop['customerCode']}] ({lines})"
            stop_options[stop["customerCode"]] = label
        
        return self.async_show_form(
            step_id="select_stop",
            data_schema=vol.Schema({
                vol.Required(CONF_STOP_CUSTOMER_CODE): vol.In(stop_options),
            }),
            errors=errors,
        )

    async def async_step_options(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the options step of the config flow."""
        errors = {}
        
        if user_input is not None:
            # Create entry with all collected data
            return self.async_create_entry(
                title=f"{self.selected_stop["description"]} - ({self.selected_stop["customerCode"]})",
                data={
                    CONF_COOKIE: self.cookie,
                    CONF_STOP_CUSTOMER_CODE: self.selected_stop["customerCode"],
                    CONF_STOP_DESCRIPTION: self.selected_stop["description"],
                    CONF_STOP_ADDRESS: self.selected_stop["address"],
                    CONF_STOP_CODE: self.selected_stop["code"],
                    CONF_STOP_LINES: self.selected_stop.get("lines", []),
                    CONF_LINE_WHITELIST: user_input.get(CONF_LINE_WHITELIST, []),
                    CONF_CREATE_ZONE: user_input.get(CONF_CREATE_ZONE, False),
                    CONF_SCAN_INTERVAL: user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                    CONF_FAST_SCAN_INTERVAL: user_input.get(CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL),
                    CONF_ENABLE_UPDATE_ENTITY: user_input.get(CONF_ENABLE_UPDATE_ENTITY, ""),
                    CONF_ENABLE_FAST_UPDATE_ENTITY: user_input.get(CONF_ENABLE_FAST_UPDATE_ENTITY, ""),
                },
            )
        
        # Get line data for this stop to display descriptions
        line_options = {}
        client = GiromilanoClient(self.hass, self.cookie)
        try:
            # Get detailed stop data to access line descriptions
            stop_data = await client.get_stop_data(self.selected_stop["customerCode"])
            await client.close()
            
            # Create line options with code and description
            for line in stop_data.get("lines", []):
                line_code = line.get("line_code", "")
                line_desc = line.get("line_description", "")
                if line_code:
                    line_options[line_code] = f"{line_code} - {line_desc}"
        except Exception as error:
            _LOGGER.error("Error getting line descriptions: %s", error)
            # Fallback to just using line codes if we can't get descriptions
            line_options = {line: line for line in self.selected_stop.get("lines", [])}
            
        return self.async_show_form(
            step_id="options",
            data_schema=vol.Schema({
                vol.Optional(CONF_LINE_WHITELIST, default=[]): cv.multi_select(line_options),
                vol.Optional(CONF_CREATE_ZONE, default=False): bool,
                vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): int,
                vol.Optional(CONF_FAST_SCAN_INTERVAL, default=DEFAULT_FAST_SCAN_INTERVAL): int,
                vol.Optional(CONF_ENABLE_UPDATE_ENTITY): str,
                vol.Optional(CONF_ENABLE_FAST_UPDATE_ENTITY): str,
            }),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Get the options flow for this handler."""
        return OptionsFlow(config_entry)


class OptionsFlow(config_entries.OptionsFlow):
    """Handle options."""

    async def async_step_init(self, user_input=None):
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        options = {
            vol.Optional(
                CONF_LINE_WHITELIST,
                default=self.config_entry.data.get(CONF_LINE_WHITELIST, []),
            ): cv.multi_select(
                {line: line for line in self.config_entry.data.get(CONF_STOP_LINES, [])}
            ),
            vol.Optional(
                CONF_SCAN_INTERVAL,
                default=self.config_entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
            ): int,
            vol.Optional(
                CONF_FAST_SCAN_INTERVAL,
                default=self.config_entry.data.get(CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL),
            ): int,
            vol.Optional(
                CONF_ENABLE_UPDATE_ENTITY,
                default=self.config_entry.data.get(CONF_ENABLE_UPDATE_ENTITY, ""),
            ): str,
            vol.Optional(
                CONF_ENABLE_FAST_UPDATE_ENTITY,
                default=self.config_entry.data.get(CONF_ENABLE_FAST_UPDATE_ENTITY, ""),
            ): str,
        }

        return self.async_show_form(step_id="init", data_schema=vol.Schema(options))
