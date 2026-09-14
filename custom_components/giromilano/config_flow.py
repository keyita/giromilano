"""Config flow to set up and reconfigure a GiroMilano stop."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import config_validation as cv

from .client import CannotConnect, GiromilanoClient
from .const import (
    CONF_COOKIE,
    CONF_CREATE_ZONE,
    CONF_FAST_MODE_ENTITY,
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

STEP_USER_SCHEMA = vol.Schema({vol.Required(CONF_COOKIE): str})
STEP_SEARCH_SCHEMA = vol.Schema({vol.Required("query"): str})


async def validate_cookie(hass: HomeAssistant, cookie: str) -> bool:
    """Validate the cookie by making a test API call."""
    client = GiromilanoClient(hass, cookie)
    try:
        await client.search_stops("test")
    except CannotConnect:
        return False
    return True


def stop_label(stop: dict[str, Any]) -> str:
    """Human-readable one-line label for a stop search result."""
    lines = ", ".join(stop.get("lines", []))
    return (
        f"{stop['description']} - {stop['address']} [{stop['customerCode']}] ({lines})"
    )


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for GiroMilano ATM."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow state."""
        self.cookie: str | None = None
        self.stops: list[dict[str, Any]] | None = None
        self.selected_stop: dict[str, Any] | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> OptionsFlow:
        """Create the options flow handler for an existing entry."""
        return OptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the cookie step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            cookie = user_input[CONF_COOKIE]
            if await validate_cookie(self.hass, cookie):
                self.cookie = cookie
                return await self.async_step_search()
            errors["base"] = "invalid_cookie"

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
        )

    async def async_step_search(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the stop search step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            client = GiromilanoClient(self.hass, self.cookie)
            try:
                self.stops = await client.search_stops(user_input["query"])
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                if not self.stops:
                    errors["base"] = "no_stops_found"
                else:
                    return await self.async_step_select_stop()

        return self.async_show_form(
            step_id="search",
            data_schema=STEP_SEARCH_SCHEMA,
            errors=errors,
        )

    async def async_step_select_stop(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the stop selection step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            selected_code = user_input[CONF_STOP_CUSTOMER_CODE]
            self.selected_stop = next(
                (s for s in self.stops or [] if s["customerCode"] == selected_code),
                None,
            )
            if self.selected_stop is None:
                errors["base"] = "invalid_stop"
            else:
                # Prevent duplicate entries for the same stop
                await self.async_set_unique_id(
                    f"{DOMAIN}_{self.selected_stop['customerCode']}"
                )
                self._abort_if_unique_id_configured()
                return await self.async_step_options()

        stop_options = {s["customerCode"]: stop_label(s) for s in self.stops or []}
        return self.async_show_form(
            step_id="select_stop",
            data_schema=vol.Schema(
                {vol.Required(CONF_STOP_CUSTOMER_CODE): vol.In(stop_options)}
            ),
            errors=errors,
        )

    async def async_step_options(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the per-stop options step."""
        if user_input is not None:
            stop = self.selected_stop
            return self.async_create_entry(
                title=stop_label(stop),
                data={
                    CONF_COOKIE: self.cookie,
                    CONF_STOP_CUSTOMER_CODE: stop["customerCode"],
                    CONF_STOP_DESCRIPTION: stop["description"],
                    CONF_STOP_ADDRESS: stop["address"],
                    CONF_STOP_CODE: stop["code"],
                    CONF_STOP_LINES: stop.get("lines", []),
                    CONF_LINE_WHITELIST: user_input[CONF_LINE_WHITELIST],
                    CONF_CREATE_ZONE: user_input[CONF_CREATE_ZONE],
                    CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                    CONF_FAST_SCAN_INTERVAL: user_input[CONF_FAST_SCAN_INTERVAL],
                },
            )

        # Offer the lines reported by the stop search; details come from the poll
        line_options = {line: line for line in self.selected_stop.get("lines", [])}
        return self.async_show_form(
            step_id="options",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_LINE_WHITELIST, default=[]): cv.multi_select(
                        line_options
                    ),
                    vol.Optional(CONF_CREATE_ZONE, default=False): bool,
                    vol.Optional(
                        CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL
                    ): vol.All(vol.Coerce(int), vol.Range(min=30)),
                    vol.Optional(
                        CONF_FAST_SCAN_INTERVAL, default=DEFAULT_FAST_SCAN_INTERVAL
                    ): vol.All(vol.Coerce(int), vol.Range(min=10)),
                }
            ),
        )


class OptionsFlow(config_entries.OptionsFlow):
    """Handle options for an existing GiroMilano entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage line whitelist, cadences, fast-mode gate and cookie renewal."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        data = self.config_entry.data
        options = self.config_entry.options
        settings = {**data, **options}

        schema: dict[Any, Any] = {
            vol.Optional(
                CONF_LINE_WHITELIST,
                description={"suggested_value": settings.get(CONF_LINE_WHITELIST, [])},
            ): cv.multi_select({line: line for line in data.get(CONF_STOP_LINES, [])}),
            vol.Optional(
                CONF_SCAN_INTERVAL,
                description={
                    "suggested_value": settings.get(
                        CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
                    )
                },
            ): vol.All(vol.Coerce(int), vol.Range(min=30)),
            vol.Optional(
                CONF_FAST_SCAN_INTERVAL,
                description={
                    "suggested_value": settings.get(
                        CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL
                    )
                },
            ): vol.All(vol.Coerce(int), vol.Range(min=10)),
            vol.Optional(
                CONF_FAST_MODE_ENTITY,
                description={"suggested_value": settings.get(CONF_FAST_MODE_ENTITY)},
            ): vol.Any(None, str),
        }

        return self.async_show_form(step_id="init", data_schema=vol.Schema(schema))
