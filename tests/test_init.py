"""Test component setup."""

from datetime import timedelta

from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.giromilano.client import CannotConnect
from custom_components.giromilano.const import DOMAIN

STOP_RESPONSE = {
    "Code": "5328890",
    "Description": "P.za Firenze",
    "CustomerCode": "10989",
    "Address": "P.za Firenze",
    "Municipality": "Milano",
    "Location": {"X": 9.15, "Y": 45.48},
    "Lines": [
        {
            "Line": {
                "LineId": "19",
                "LineCode": "19",
                "LineDescription": "P.za Castelli - Lambrate FS M2",
            },
            "Direction": "1",
            "WaitMessage": "8 min",
            "JourneyPatternId": "19_1",
            "TrafficBulletins": [],
        }
    ],
}


def _make_entry(**extra):
    data = {
        "cookie": "test_cookie",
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


async def test_setup_creates_sensor_and_zone(hass, aioclient_mock):
    """Setup polls once, creates the departure sensor and (opted-in) zone."""
    aioclient_mock.request(
        "GET",
        "https://giromilano.atm.it/proxy.tpportal/api/tpPortal/geodata/pois/stops/10989",
        json=STOP_RESPONSE,
    )
    entry = _make_entry(create_zone=True)
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19")
    assert state is not None
    assert state.state == "8"

    zone_state = hass.states.get("zone.atm_p_za_firenze")
    assert zone_state is not None


async def test_setup_without_zone_opt_in(hass, aioclient_mock):
    """No zone is created unless the entry opted in."""
    aioclient_mock.request(
        "GET",
        "https://giromilano.atm.it/proxy.tpportal/api/tpPortal/geodata/pois/stops/10989",
        json=STOP_RESPONSE,
    )
    entry = _make_entry()
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert hass.states.get("zone.atm_p_za_firenze") is None
    assert hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19") is not None


async def test_fast_mode_gate_switches_cadence(hass, aioclient_mock):
    """Gate off -> slow interval; gate on -> fast interval after next refresh."""
    aioclient_mock.request(
        "GET",
        "https://giromilano.atm.it/proxy.tpportal/api/tpPortal/geodata/pois/stops/10989",
        json=STOP_RESPONSE,
    )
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


async def test_setup_retries_on_transport_error(hass, aioclient_mock):
    """A transport failure at first retry setup (ConfigEntryNotReady)."""
    aioclient_mock.request(
        "GET",
        "https://giromilano.atm.it/proxy.tpportal/api/tpPortal/geodata/pois/stops/10989",
        exc=CannotConnect("down"),
    )
    entry = _make_entry()
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id) is False
    await hass.async_block_till_done()

    assert hass.states.get("sensor.p_za_firenze_12345_p_za_firenze_19") is None
