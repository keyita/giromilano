"""Test the GiroMilano ATM config flow."""

from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.giromilano.client import CannotConnect
from custom_components.giromilano.config_flow import stop_label, window_options
from custom_components.giromilano.const import (
    CONF_POLL_START,
    CONF_POLL_UNTIL,
    CONF_STALE_AFTER,
    DEFAULT_STALE_AFTER,
    DOMAIN,
)

SEARCH_RESULT = {
    "customerCode": "10989",
    "description": "Test Stop",
    "address": "Test Address",
    "lines": ["1", "2"],
    "location": {"lat": 45.4, "lon": 9.1},
    "municipality": "Milano",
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
    assert result["title"] == "Test Stop - Test Address [10989] (1, 2)"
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
            "stale_after": 300,
            "cookie": "new_cookie",
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY

    # Options carry the edits; data is untouched (overlay read wins)
    assert mock_entry.options["line_whitelist"] == ["2"]
    assert mock_entry.options["cookie"] == "new_cookie"
    assert mock_entry.options["stale_after"] == 300
    assert mock_entry.data["cookie"] == "old_cookie"

    from custom_components.giromilano import entry_settings

    settings = entry_settings(mock_entry)
    assert settings["scan_interval"] == 60
    assert settings["cookie"] == "new_cookie"


async def test_options_flow_stores_the_polling_window(hass):
    """Both window boundaries land as HH:MM strings; empty means all day."""
    mock_entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "customer_code": "10989",
            "description": "Test Stop",
            "lines": ["1"],
            "scan_interval": 300,
            "fast_scan_interval": 30,
        },
    )
    mock_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "scan_interval": 300,
            "poll_start": "07:00:00",
            "poll_until": "23:00:00",
            "stale_after": 600,
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    # Seconds are dropped: a window that opens at 07:00:30 is nobody's intent.
    assert mock_entry.options["poll_start"] == "07:00"
    assert mock_entry.options["poll_until"] == "23:00"

    # Clearing both fields means "poll all day", which is None, not midnight.
    # The dialog submits a cleared field as an empty string; the lenient
    # selector maps it to a stored None.
    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"scan_interval": 300, "poll_start": "", "poll_until": "", "stale_after": 600},
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert mock_entry.options["poll_start"] is None
    assert mock_entry.options["poll_until"] is None


async def test_options_flow_rejects_a_grace_shorter_than_the_cadence(hass):
    """A stale window the next poll cannot outlive is refused, with the form intact."""
    mock_entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "customer_code": "10989",
            "description": "Test Stop",
            "lines": ["1"],
            "scan_interval": 300,
            "fast_scan_interval": 30,
        },
    )
    mock_entry.add_to_hass(hass)

    result = await hass.config_entries.options.async_init(mock_entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {"scan_interval": 300, "stale_after": 300},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "stale_after_below_scan_interval"}
    # The form comes back offering a workable grace — the submitted one lifted
    # clear of the cadence it was rejected against — rather than the value
    # that was refused.
    schema = result["data_schema"]
    field = next(
        field
        for field in schema.schema
        if getattr(field, "schema", None) == "stale_after"
    )
    assert field.description["suggested_value"] > 300


def test_stop_label_drops_an_address_that_repeats_the_name():
    """Many poles answer the same string for description and address.

    This label is both the config entry's title (the hub card) and the row in
    the stop picker, so printing the stop's name twice is what the user reads.
    """
    firenze = {"description": "P.za Firenze", "address": "P.za Firenze"}
    assert stop_label({**SEARCH_RESULT, **firenze}) == "P.za Firenze [10989] (1, 2)"

    assert stop_label(SEARCH_RESULT) == "Test Stop - Test Address [10989] (1, 2)"
    # A missing address must not leave a dangling separator behind.
    assert stop_label({**SEARCH_RESULT, "address": None}) == "Test Stop [10989] (1, 2)"


def test_window_options_tolerates_a_hand_edited_stale_after():
    """Entry data is hand-editable on disk; an unreadable grace must not raise.

    window_options() parses the grace through seconds_setting(), the same
    tolerant read the rest of the flow uses: a valid value behaves
    identically, a broken one falls back to the default instead of erroring.
    """
    stored = window_options(
        {CONF_POLL_START: "07:00", CONF_POLL_UNTIL: "23:00", CONF_STALE_AFTER: "900"}
    )
    assert stored[CONF_STALE_AFTER] == 900
    assert stored[CONF_POLL_START] == "07:00"

    broken = window_options({CONF_STALE_AFTER: "not-a-number"})
    assert broken[CONF_STALE_AFTER] == DEFAULT_STALE_AFTER

    missing = window_options({})
    assert missing[CONF_STALE_AFTER] == DEFAULT_STALE_AFTER


async def test_both_forms_can_be_serialized_for_the_frontend(hass):
    """A form the frontend cannot render is a broken flow, whatever validates.

    The dialog's schema is serialized with probatio.to_field_list before it
    ever reaches the browser. Its predecessor voluptuous_serialize handled a
    bare selector but not a compound wrapping one — a ``vol.Any(None, "",
    TimeSelector())`` field made the whole step answer 500, which the UI then
    surfaces as a baffling "extra keys not allowed" on an unrelated step's
    key. This pins the serializability of both forms, the exact way the flow
    manager serializes them.
    """
    import probatio

    from homeassistant.helpers import config_validation as cv

    from custom_components.giromilano.config_flow import ConfigFlow, OptionsFlow

    create_flow = ConfigFlow()
    create_flow.selected_stop = SEARCH_RESULT

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "customer_code": "10989",
            "description": "Test Stop",
            "lines": ["1"],
            "scan_interval": 300,
            "fast_scan_interval": 30,
        },
    )
    entry.add_to_hass(hass)
    options_flow = OptionsFlow()
    options_flow.hass = hass
    # The entry is looked up through the handler domain binding: this is what
    # `async_get_options_flow` wires up in production.
    options_flow.handler = entry.entry_id

    settings = {**entry.data, **entry.options}
    for schema in (create_flow._options_schema({}), options_flow._schema(settings)):
        # The manager converts the whole schema; ValueError here is the 500.
        probatio.to_field_list(schema, custom_serializer=cv.custom_serializer)
