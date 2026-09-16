"""Test component setup."""

from datetime import timedelta
from unittest.mock import AsyncMock, patch

import httpx
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.giromilano.client import CannotConnect
from custom_components.giromilano.const import DOMAIN

GET_STOP = "custom_components.giromilano.client.GiromilanoClient.get_stop_data"


def _stop_data():
    """The payload get_stop_data would map for the P.za Firenze stop."""
    return {
        "stop_info": {
            "code": "5328890",
            "description": "P.za Firenze",
            "customer_code": "10989",
            "address": "P.za Firenze",
            "municipality": "Milano",
            "location": {"lat": 45.48, "lon": 9.15},
        },
        "lines": [
            {
                "line_id": "19",
                "line_code": "19",
                "line_description": "P.za Castelli - Lambrate FS M2",
                "direction": "1",
                "wait_message": "8 min",
                "journey_pattern_id": "19_1",
                "traffic_bulletins": [],
            }
        ],
        "traffic_bulletins": [],
    }


def _make_entry(**extra):
    data = {
        "customer_code": "10989",
        "description": "P.za Firenze",
        "code": "12345",
        "lines": ["19"],
        "line_whitelist": [],
        "scan_interval": 300,
        "fast_scan_interval": 30,
    }
    data.update(extra)
    return MockConfigEntry(domain=DOMAIN, data=data)


async def test_setup_creates_sensor_and_zone(hass):
    """Setup polls once, creates the departure sensor and (opted-in) zone."""
    with patch(GET_STOP, new=AsyncMock(return_value=_stop_data())):
        entry = _make_entry(create_zone=True)
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19")
    assert state is not None
    assert state.state == "8"

    zone_state = hass.states.get("zone.atm_p_za_firenze")
    assert zone_state is not None


async def test_setup_without_zone_opt_in(hass):
    """No zone is created unless the entry opted in."""
    with patch(GET_STOP, new=AsyncMock(return_value=_stop_data())):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("zone.atm_p_za_firenze") is None
    assert hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19") is not None


async def test_setup_with_legacy_cookie_entry(hass):
    """Entries created by v1 (cookie in data) still set up fine."""
    with patch(GET_STOP, new=AsyncMock(return_value=_stop_data())):
        entry = _make_entry(cookie="legacy_cookie")
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.runtime_data.client.cookie_token == "legacy_cookie"
    assert hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19") is not None


async def test_fast_mode_gate_switches_cadence(hass):
    """Gate off -> slow interval; gate on -> fast interval after next refresh."""
    with patch(GET_STOP, new=AsyncMock(return_value=_stop_data())):
        entry = _make_entry(fast_mode_entity="input_boolean.commuting")
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        assert coordinator.update_interval == timedelta(seconds=300)

        hass.states.async_set("input_boolean.commuting", "on")
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert coordinator.update_interval == timedelta(seconds=30)


async def test_setup_retries_on_transport_error(hass):
    """A transport failure at first refresh leaves the entry not ready."""
    with patch(GET_STOP, new=AsyncMock(side_effect=CannotConnect("down"))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id) is False
        await hass.async_block_till_done()

    assert hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19") is None


async def test_unload_closes_the_http_client(hass):
    """Unloading the entry closes the underlying HTTP/2 client."""
    with patch(GET_STOP, new=AsyncMock(return_value=_stop_data())):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    client = entry.runtime_data.client
    client._client = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: httpx.Response(200, json={}))
    )
    assert client._client is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert client._client is None
