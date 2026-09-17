"""Test component setup."""

from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import httpx
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.const import EntityCategory
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.giromilano.client import CannotConnect
from custom_components.giromilano.const import (
    DOMAIN,
    MORE_INFO_ATTRIBUTE,
    MORE_INFO_ELEMENT,
)
from custom_components.giromilano.sensor import (
    GiromilanoDepartureSensor,
    GiromilanoStopSensor,
)

GET_STOP = "custom_components.giromilano.client.GiromilanoClient.get_stop_data"

BULLETIN = {
    "title": "Deviazione <b>linea 19</b>",
    "body": "<p>Dal 3 settembre <strong>deviazione</strong> in via Varesina.</p>",
    "publication_date": "2026-09-03T00:00:00",
    "expiration_date": "2026-09-20T00:00:00",
}

WAITS = {"19": "8 min", "57": "In arrivo", "48": "ricalcolo", "Q78": None}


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

    state = hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19")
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
    assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19") is not None


async def test_setup_with_legacy_cookie_entry(hass):
    """Entries created by v1 (cookie in data) still set up fine."""
    with patch(GET_STOP, new=AsyncMock(return_value=_stop_data())):
        entry = _make_entry(cookie="legacy_cookie")
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.runtime_data.client.cookie_token == "legacy_cookie"
    assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19") is not None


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

    assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19") is None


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


def _line(code, wait_message, *, bulletins=()):
    """One line of a stop payload, as client.get_stop_data maps it."""
    return {
        "line_id": code,
        "line_code": code,
        "line_description": f"Capolinea {code}",
        "direction": "1",
        "wait_message": wait_message,
        "journey_pattern_id": f"{code}_1",
        "timetable_url": f"https://orari.atm.it/{code}_10989.pdf",
        "traffic_bulletins": list(bulletins),
    }


def _payload(codes=("19", "57", "Q78"), *, bulletins=False):
    """A multi-line payload; waits differ per line to exercise ordering."""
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
            _line(code, WAITS.get(code), bulletins=(BULLETIN,) if bulletins else ())
            for code in codes
        ],
        "traffic_bulletins": [],
    }


async def test_coordinator_reports_armed_interval_and_live_gate(hass):
    """The armed interval lags the gate by one cycle, so both are reported."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload())):
        entry = _make_entry(fast_mode_entity="input_boolean.commuting")
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        assert coordinator.fast_mode_active is False
        assert coordinator.effective_scan_interval == 300

        hass.states.async_set("input_boolean.commuting", "on")
        await hass.async_block_till_done()

        # The gate is open but nothing has been re-armed yet: reporting a single
        # synthesized number here would be wrong for up to scan_interval seconds.
        assert coordinator.fast_mode_active is True
        assert coordinator.effective_scan_interval == 300

        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert coordinator.effective_scan_interval == 30


async def test_stop_sensor_reports_every_line_despite_the_whitelist(hass):
    """The whitelist filters per-line sensors only, never the stop snapshot."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload())):
        entry = _make_entry(line_whitelist=["19"])
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19") is not None
    assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_57") is None

    stop = hass.states.get("sensor.p_za_firenze_10989")
    assert stop.state == "P.za Firenze"
    assert stop.attributes["stop_code"] == "5328890"
    assert stop.attributes["stop_address"] == "P.za Firenze"
    assert stop.attributes["latitude"] == 45.48
    assert stop.attributes["longitude"] == 9.15
    assert stop.attributes["line_count"] == 3
    assert stop.attributes["summary"] == "19: 8 min · 57: In arrivo · Q78: —"
    assert [line["line_code"] for line in stop.attributes["lines_data"]] == [
        "19",
        "57",
        "Q78",
    ]
    assert [line["minutes"] for line in stop.attributes["lines_data"]] == [8, 0, None]
    assert stop.attributes["timetable_urls"] == [
        "https://orari.atm.it/19_10989.pdf",
        "https://orari.atm.it/57_10989.pdf",
        "https://orari.atm.it/Q78_10989.pdf",
    ]
    # The vehicle at the stop is the soonest departure, and it counts as 0.
    assert stop.attributes["next_departure"] == {
        "line_code": "57",
        "wait_message": "In arrivo",
        "minutes": 0,
    }
    assert stop.attributes["refresh_interval"] == 300
    assert stop.attributes["fast_mode"] is False
    assert stop.attributes["missing_lines"] == []
    assert stop.attributes["last_update"] is not None


async def test_stop_sensor_consolidates_and_strips_bulletins(hass):
    """The same bulletin on three lines becomes one plain-text entry."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(bulletins=True))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    bulletins = hass.states.get("sensor.p_za_firenze_10989").attributes["traffic_bulletins"]
    assert len(bulletins) == 1
    assert bulletins[0]["title"] == "Deviazione linea 19"
    assert bulletins[0]["line_codes"] == ["19", "57", "Q78"]
    assert bulletins[0]["body"] == "Dal 3 settembre deviazione in via Varesina."
    assert bulletins[0]["publication_date"] == "2026-09-03T00:00:00"


def test_volatile_attributes_are_kept_out_of_the_recorder():
    """The per-poll snapshot must not be written to the DB; the state still has it."""
    assert {
        "summary",
        "lines",
        "lines_data",
        "traffic_bulletins",
        "timetable_urls",
        "missing_lines",
    } <= set(GiromilanoStopSensor._unrecorded_attributes)
    assert "traffic_bulletins" in GiromilanoDepartureSensor._unrecorded_attributes


async def test_departure_sensor_goes_unavailable_when_its_line_disappears(hass):
    """A line missing from a fresh payload is gone, not merely without a wait."""
    payloads = [_payload(("19", "57")), _payload(("19",))]
    with patch(GET_STOP, new=AsyncMock(side_effect=payloads)):
        entry = _make_entry(lines=["19", "57"], line_whitelist=["19", "57"])
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # Line 57 answers "In arrivo" here, so it reads as an imminent 0.
        assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_57").state == "0"

        await entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    assert (
        hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_57").state == "unavailable"
    )
    assert hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19").state == "8"
    assert hass.states.get("sensor.p_za_firenze_10989").attributes["missing_lines"] == ["57"]


async def test_arriving_vehicle_is_tracked_as_zero_minutes(hass):
    """The vendor's arriving answer is a countdown under two minutes, not a gap.

    Reporting it as unknown used to merge it with "ricalcolo", which means the
    opposite thing: the vehicle just passed and the forecast is being recomputed.
    """
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("57",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_57")
    assert state.state == "0"
    assert state.attributes["wait_message"] == "In arrivo"


async def test_recalculated_forecast_stays_unknown_and_available(hass):
    """"ricalcolo" is a real answer too, so the entity must not read unavailable."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("48",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_48")
    assert state.state == "unknown"
    assert state.attributes["wait_message"] == "ricalcolo"


async def test_failed_poll_keeps_the_diagnostics_reporting(hass):
    """Staleness is only visible if the freshness entities survive the outage."""
    payloads = [_payload(("19",)), CannotConnect("down")]
    with patch(GET_STOP, new=AsyncMock(side_effect=payloads)):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        last_success = coordinator.last_update_success_time
        assert last_success is not None

        await coordinator.async_refresh()
        await hass.async_block_till_done()

    # A failed poll must not move the timestamp it failed to advance.
    assert coordinator.last_update_success is False
    assert coordinator.last_update_success_time == last_success

    assert hass.states.get("sensor.p_za_firenze_10989").state == "unavailable"
    assert (
        hass.states.get("sensor.p_za_firenze_10989_p_za_firenze_19").state == "unavailable"
    )

    stale = hass.states.get("sensor.p_za_firenze_10989_last_update")
    # Home Assistant renders timestamp states at whole-second resolution.
    assert abs((datetime.fromisoformat(stale.state) - last_success).total_seconds()) < 1
    assert stale.attributes["last_update_success"] is False
    assert stale.attributes["refresh_interval"] == 300

    interval = hass.states.get("sensor.p_za_firenze_10989_refresh_interval")
    assert interval.state == "300"
    assert interval.attributes["fast_mode"] is False


async def test_diagnostic_entities_are_typed_correctly(hass):
    """Timestamps need no state_class, durations do; both are diagnostic."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registry = er.async_get(hass)

    last_update = registry.async_get("sensor.p_za_firenze_10989_last_update")
    assert last_update.entity_category is EntityCategory.DIAGNOSTIC
    assert last_update.unit_of_measurement is None
    assert last_update.original_device_class is SensorDeviceClass.TIMESTAMP

    state = hass.states.get("sensor.p_za_firenze_10989_last_update")
    assert state.attributes["device_class"] == SensorDeviceClass.TIMESTAMP
    assert "state_class" not in state.attributes

    interval = registry.async_get("sensor.p_za_firenze_10989_refresh_interval")
    assert interval.entity_category is EntityCategory.DIAGNOSTIC
    assert interval.unit_of_measurement == "s"

    interval_state = hass.states.get("sensor.p_za_firenze_10989_refresh_interval")
    assert interval_state.state == "300"
    assert interval_state.attributes["scan_interval"] == 300
    assert interval_state.attributes["fast_scan_interval"] == 30


async def test_device_links_to_the_giromilano_site(hass):
    """The device page gets a link home, since the payload has no stop URL."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    device = dr.async_get(hass).async_get_device({(DOMAIN, entry.entry_id)})
    assert device is not None
    assert device.configuration_url == "https://giromilano.atm.it/"


async def test_device_is_named_after_the_stop_code_not_the_poi_code(hass):
    """Entity ids follow the stop's customer code, the one the site shows.

    The vendor's POI code (5328890 in this payload, an internal number no user
    ever sees) must not leak into the device name, or every entity id built from
    it becomes unrecognisable next to the stop code.
    """
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    device = dr.async_get(hass).async_get_device({(DOMAIN, entry.entry_id)})
    assert device is not None
    assert device.name == "P.za Firenze [10989]"
    assert hass.states.get("sensor.p_za_firenze_10989").attributes["stop_code"] == "5328890"


async def test_every_entity_carries_the_more_info_hook(hass):
    """Clicking any of them must open the stop view, not the attribute table."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registered = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    # stop snapshot + last update + refresh interval + one departure sensor
    assert len(registered) == 4
    for entity in registered:
        state = hass.states.get(entity.entity_id)
        assert state.attributes[MORE_INFO_ATTRIBUTE] == MORE_INFO_ELEMENT


async def test_repeated_line_entries_create_a_single_sensor(hass):
    """The payload can repeat one line per direction; sensors are per key."""
    payload = _payload(("19",))
    payload["lines"].append(dict(payload["lines"][0]))

    with patch(GET_STOP, new=AsyncMock(return_value=payload)):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registered = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    # The stop snapshot, the two diagnostics, and one sensor for the duplicated line.
    assert sorted(e.entity_id for e in registered) == [
        "sensor.p_za_firenze_10989",
        "sensor.p_za_firenze_10989_last_update",
        "sensor.p_za_firenze_10989_p_za_firenze_19",
        "sensor.p_za_firenze_10989_refresh_interval",
    ]


async def test_next_departure_absent_while_the_forecast_is_recalculated(hass):
    """A stop whose only answer is "ricalcolo" has no departure to report."""
    with patch(GET_STOP, new=AsyncMock(return_value=_payload(("48",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    stop = hass.states.get("sensor.p_za_firenze_10989")
    assert stop.attributes["next_departure"] is None
    assert stop.attributes["summary"] == "48: ricalcolo"
