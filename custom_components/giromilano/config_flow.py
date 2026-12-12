"""Config flow to set up and reconfigure a GiroMilano stop."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.selector import TimeSelector
from homeassistant.util import dt as dt_util

from . import stale_after_seconds
from .client import CannotConnect, GiromilanoClient
from .const import (
    CONF_COOKIE,
    CONF_CREATE_ZONE,
    CONF_FAST_SCAN_INTERVAL,
    CONF_LINE_WHITELIST,
    CONF_POLL_START,
    CONF_POLL_UNTIL,
    CONF_SCAN_INTERVAL,
    CONF_STALE_AFTER,
    CONF_STOP_ADDRESS,
    CONF_STOP_CUSTOMER_CODE,
    CONF_STOP_DESCRIPTION,
    CONF_STOP_LINES,
    DEFAULT_FAST_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STALE_AFTER,
    DOMAIN,
    MIN_STALE_AFTER,
)

STEP_COOKIE_SCHEMA = vol.Schema({vol.Required(CONF_COOKIE): str})


def seconds_setting(settings: dict[str, Any], key: str, default: int) -> int:
    """Read a whole-number option, falling back to the default when unusable.

    Entry data is hand-editable on disk, and a value that cannot be read must
    not take the options form down with it.
    """
    try:
        return int(settings.get(key, default))
    except (TypeError, ValueError):
        return default


def suggested_stale_after(settings: dict[str, Any]) -> int:
    """Grace period to offer: at least the cadence it guards.

    Offering a value the cross-field check rejects would turn "reopen the
    options and press submit" into a validation error the user did not cause.
    """
    scan_interval = seconds_setting(settings, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    return max(stale_after_seconds(settings), scan_interval + 60)


def normalise_time(value: Any) -> str | None:
    """Store a window boundary as ``HH:MM``; None means "not set".

    The time selector hands back a string and entry storage holds strings, so
    the two are reconciled here. Seconds are deliberately dropped: a polling
    window that opens at 07:00:30 is not something anyone asks for, and keeping
    them would make "start == end" harder to recognise as "all day".
    """
    if not value:
        return None
    try:
        return dt_util.parse_time(value).strftime("%H:%M")
    except (TypeError, ValueError):
        return None


def window_options(raw_input: dict[str, Any]) -> dict[str, Any]:
    """The window and grace fields, normalised for storage.

    The time selector hands back a string and entry storage holds strings, so
    the two are reconciled here. Seconds are deliberately dropped: a polling
    window that opens at 07:00:30 is not something anyone asks for, and keeping
    them would make "start == end" harder to recognise as "all day".
    A submitted field that is empty clears the boundary as the user meant it to.
    """
    return {
        CONF_POLL_START: normalise_time(raw_input.get(CONF_POLL_START)),
        CONF_POLL_UNTIL: normalise_time(raw_input.get(CONF_POLL_UNTIL)),
        CONF_STALE_AFTER: seconds_setting(
            raw_input, CONF_STALE_AFTER, DEFAULT_STALE_AFTER
        ),
    }


class OptionalTimeSelector(TimeSelector):
    """A time field a user can clear.

    The stock selector rejects an empty value, but clearing the field is how
    "poll all day" is un-set again, and the dialog submits a cleared field as
    an empty string. Validation alone would refuse it.

    The lenience lives in ``__call__`` deliberately: the form's serializer
    reads the selector's *config*, not its validation, so this serializes
    exactly like the stock selector and the frontend renders the same time
    picker. The alternative — ``vol.Any(None, "", TimeSelector())`` around the
    field — is what this replaces: voluptuous_serialize cannot convert a
    compound, and the whole form then answers 500 before any validation runs.
    """

    def __call__(self, data: Any) -> str | None:
        """Accept an empty or absent value as None."""
        if data in (None, ""):
            return None
        return super().__call__(data)


def window_schema(settings: dict[str, Any]) -> dict[Any, Any]:
    """The two daily-window fields, offering whatever is currently set."""
    fields: dict[Any, Any] = {}
    for key in (CONF_POLL_START, CONF_POLL_UNTIL):
        boundary = normalise_time(settings.get(key))
        fields[
            vol.Optional(
                key, description={"suggested_value": boundary} if boundary else {}
            )
        ] = OptionalTimeSelector()
    return fields


def grace_expires_before_the_next_poll(settings: dict[str, Any]) -> bool:
    """Whether a grace period is too short to be one.

    Readings older than the grace window go unavailable, so a window no longer
    than the cadence would expire every reading before the next poll could
    replace it — the stop would blink in and out of availability on a schedule.
    Read from the whole settings, stored and submitted together, so a missing
    field falls back to what is in force rather than to an exception.
    """
    return seconds_setting(
        settings, CONF_STALE_AFTER, DEFAULT_STALE_AFTER
    ) <= seconds_setting(settings, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)


def stop_label(stop: dict[str, Any]) -> str:
    """Human-readable one-line label for a stop search result.

    The API often repeats the description as the address — the P.za Firenze pole
    answers "P.za Firenze" to both — so the address is kept only when it says
    something else, and the stop's name is not printed twice.
    """
    description = (stop.get("description") or "").strip()
    address = (stop.get("address") or "").strip()
    place = (
        f"{description} - {address}"
        if address and address.casefold() != description.casefold()
        else description
    )
    lines = ", ".join(stop.get("lines", []))
    return f"{place} [{stop['customerCode']}] ({lines})"


class ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for GiroMilano ATM."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow state."""
        self.cookie: str | None = None
        self.query: str | None = None
        self.stops: list[dict[str, Any]] | None = None
        self.selected_stop: dict[str, Any] | None = None

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> OptionsFlow:
        """Create the options flow handler for an existing entry."""
        return OptionsFlow()

    def _search_schema(self) -> vol.Schema:
        """Search form; the previous query is offered as a suggested value."""
        return vol.Schema(
            {vol.Required("query", description={"suggested_value": self.query}): str}
        )

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the stop search step: anonymous, no token needed."""
        if user_input is not None:
            self.query = user_input["query"]
            return await self._async_search()

        return self.async_show_form(
            step_id="user",
            data_schema=self._search_schema(),
        )

    async def async_step_cookie(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the cookie fallback shown when anonymous access is blocked."""
        if user_input is not None:
            self.cookie = user_input[CONF_COOKIE]
            return await self._async_search()

        return self.async_show_form(
            step_id="cookie",
            data_schema=STEP_COOKIE_SCHEMA,
        )

    async def _async_search(self) -> FlowResult:
        """Search stops; when blocked, fall back to a cookie and retry."""
        client = GiromilanoClient(self.cookie)
        try:
            stops = await client.search_stops(self.query)
        except CannotConnect:
            if self.cookie is None:
                return await self.async_step_cookie()
            return self.async_show_form(
                step_id="cookie",
                data_schema=STEP_COOKIE_SCHEMA,
                errors={"base": "invalid_cookie"},
            )
        finally:
            await client.async_close()

        if not stops:
            return self.async_show_form(
                step_id="user",
                data_schema=self._search_schema(),
                errors={"base": "no_stops_found"},
            )
        self.stops = stops
        return await self.async_step_select_stop()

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
            if grace_expires_before_the_next_poll(user_input):
                return self.async_show_form(
                    step_id="options",
                    data_schema=self._options_schema(user_input),
                    errors={"base": "stale_after_below_scan_interval"},
                )
            stop = self.selected_stop
            data = {
                CONF_STOP_CUSTOMER_CODE: stop["customerCode"],
                CONF_STOP_DESCRIPTION: stop["description"],
                CONF_STOP_ADDRESS: stop["address"],
                CONF_STOP_LINES: stop.get("lines", []),
                CONF_LINE_WHITELIST: user_input[CONF_LINE_WHITELIST],
                CONF_CREATE_ZONE: user_input[CONF_CREATE_ZONE],
                CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                CONF_FAST_SCAN_INTERVAL: user_input[CONF_FAST_SCAN_INTERVAL],
                **window_options(user_input),
            }
            if self.cookie:
                data[CONF_COOKIE] = self.cookie
            return self.async_create_entry(title=stop_label(stop), data=data)

        return self.async_show_form(
            step_id="options", data_schema=self._options_schema({})
        )

    def _options_schema(self, settings: dict[str, Any]) -> vol.Schema:
        """Per-stop settings form; `settings` supplies the shown values.

        Everything the user was looking at — or has just typed, on the error
        path — is passed back in, so a rejected form comes back filled in.
        """
        # Offer the lines reported by the stop search; details come from the poll
        line_options = {line: line for line in self.selected_stop.get("lines", [])}
        return vol.Schema(
            {
                vol.Optional(
                    CONF_LINE_WHITELIST,
                    default=settings.get(CONF_LINE_WHITELIST, []),
                ): cv.multi_select(line_options),
                vol.Optional(
                    CONF_CREATE_ZONE, default=settings.get(CONF_CREATE_ZONE, False)
                ): bool,
                vol.Optional(
                    CONF_SCAN_INTERVAL,
                    default=settings.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): vol.All(vol.Coerce(int), vol.Range(min=30)),
                vol.Optional(
                    CONF_FAST_SCAN_INTERVAL,
                    default=settings.get(
                        CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL
                    ),
                ): vol.All(vol.Coerce(int), vol.Range(min=10)),
                **window_schema(settings),
                vol.Optional(
                    CONF_STALE_AFTER, default=suggested_stale_after(settings)
                ): vol.All(vol.Coerce(int), vol.Range(min=MIN_STALE_AFTER)),
            }
        )


class OptionsFlow(config_entries.OptionsFlow):
    """Handle options for an existing GiroMilano entry."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage whitelist, cadences, polling window and cookie renewal."""
        settings = {**self.config_entry.data, **self.config_entry.options}

        if user_input is not None:
            settings.update(user_input)
            if grace_expires_before_the_next_poll(user_input):
                return self.async_show_form(
                    step_id="init",
                    data_schema=self._schema(settings),
                    errors={"base": "stale_after_below_scan_interval"},
                )
            return self.async_create_entry(
                title="", data={**user_input, **window_options(settings)}
            )

        return self.async_show_form(step_id="init", data_schema=self._schema(settings))

    def _schema(self, settings: dict[str, Any]) -> vol.Schema:
        """Options form; `settings` holds the values to show in it."""
        schema: dict[Any, Any] = {
            vol.Optional(
                CONF_LINE_WHITELIST,
                description={"suggested_value": settings.get(CONF_LINE_WHITELIST, [])},
            ): cv.multi_select(
                {line: line for line in self.config_entry.data.get(CONF_STOP_LINES, [])}
            ),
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
            **window_schema(settings),
            vol.Optional(
                CONF_STALE_AFTER,
                description={"suggested_value": suggested_stale_after(settings)},
            ): vol.All(vol.Coerce(int), vol.Range(min=MIN_STALE_AFTER)),
            vol.Optional(
                CONF_COOKIE,
                description={"suggested_value": settings.get(CONF_COOKIE)},
            ): str,
        }
        return vol.Schema(schema)
