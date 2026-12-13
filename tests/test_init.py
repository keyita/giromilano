"""Test component setup."""

from datetime import datetime, time, timedelta
from unittest.mock import AsyncMock, patch

import httpx
from freezegun import freeze_time
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
    mock_restore_cache,
)

from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.sensor import SensorDeviceClass
from homeassistant.config_entries import async_setup_component
from homeassistant.const import (
    STATE_OFF,
    STATE_ON,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
    EntityCategory,
)
from homeassistant.core import State
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from custom_components.giromilano import in_window, parse_poll_window, stale_after_seconds
from custom_components.giromilano.client import CannotConnect, GiromilanoClient
from custom_components.giromilano.const import (
    CONF_POLL_START,
    CONF_POLL_UNTIL,
    CONF_STALE_AFTER,
    DEFAULT_STALE_AFTER,
    DOMAIN,
    MIN_STALE_AFTER,
    MORE_INFO_ATTRIBUTE,
    MORE_INFO_ELEMENT,
)
from custom_components.giromilano.sensor import (
    GiromilanoDepartureSensor,
    GiromilanoStopSensor,
)

GET_STOP = "custom_components.giromilano.client.GiromilanoClient.get_stop_data"

# Where line 19 is heading in the stubbed API; the real lookup reads it from
# the journey pattern's last stop, which is a call of its own.
TERMINUS = "Stazione Lambrate M2"


def _api(stop_call, *, destination=TERMINUS):
    """Both calls entry setup makes, stubbed: the stop payload and the terminus.

    The terminus lookup is decoration — nothing else in the entry depends on it
    — so tests that are not about it get a canned answer instead of a stub of
    their own to keep in step.
    """
    return patch.multiple(
        GiromilanoClient,
        get_stop_data=stop_call,
        get_journey_destination=AsyncMock(return_value=destination),
    )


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
    with _api(AsyncMock(return_value=_stop_data())):
        entry = _make_entry(create_zone=True)
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_10989_line_19")
    assert state is not None
    assert state.state == "8"

    zone_state = hass.states.get("zone.atm_p_za_firenze")
    assert zone_state is not None


async def test_setup_without_zone_opt_in(hass):
    """No zone is created unless the entry opted in."""
    with _api(AsyncMock(return_value=_stop_data())):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("zone.atm_p_za_firenze") is None
    assert hass.states.get("sensor.p_za_firenze_10989_line_19") is not None


async def test_setup_with_legacy_cookie_entry(hass):
    """Entries created by v1 (cookie in data) still set up fine."""
    with _api(AsyncMock(return_value=_stop_data())):
        entry = _make_entry(cookie="legacy_cookie")
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.runtime_data.client.cookie_token == "legacy_cookie"
    assert hass.states.get("sensor.p_za_firenze_10989_line_19") is not None


async def test_setup_retries_on_transport_error(hass):
    """A transport failure at first refresh leaves the entry not ready."""
    with _api(AsyncMock(side_effect=CannotConnect("down"))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id) is False
        await hass.async_block_till_done()

    assert hass.states.get("sensor.p_za_firenze_10989_line_19") is None


async def test_unload_closes_the_http_client(hass):
    """Unloading the entry closes the underlying HTTP/2 client."""
    with _api(AsyncMock(return_value=_stop_data())):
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


async def test_stop_sensor_reports_every_line_despite_the_whitelist(hass):
    """The whitelist filters per-line sensors only, never the stop snapshot."""
    with _api(AsyncMock(return_value=_payload())):
        entry = _make_entry(line_whitelist=["19"])
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert hass.states.get("sensor.p_za_firenze_10989_line_19") is not None
    assert hass.states.get("sensor.p_za_firenze_10989_line_57") is None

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
    with _api(AsyncMock(return_value=_payload(bulletins=True))):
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
    with _api(AsyncMock(side_effect=payloads)):
        entry = _make_entry(lines=["19", "57"], line_whitelist=["19", "57"])
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # Line 57 answers "In arrivo" here, so it reads as an imminent 0.
        assert hass.states.get("sensor.p_za_firenze_10989_line_57").state == "0"

        await entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    assert (
        hass.states.get("sensor.p_za_firenze_10989_line_57").state == "unavailable"
    )
    assert hass.states.get("sensor.p_za_firenze_10989_line_19").state == "8"
    assert hass.states.get("sensor.p_za_firenze_10989").attributes["missing_lines"] == ["57"]


async def test_arriving_vehicle_is_tracked_as_zero_minutes(hass):
    """The vendor's arriving answer is a countdown under two minutes, not a gap.

    Reporting it as unknown used to merge it with "ricalcolo", which means the
    opposite thing: the vehicle just passed and the forecast is being recomputed.
    """
    with _api(AsyncMock(return_value=_payload(("57",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_10989_line_57")
    assert state.state == "0"
    assert state.attributes["wait_message"] == "In arrivo"


async def test_recalculated_forecast_stays_unknown_and_available(hass):
    """"ricalcolo" is a real answer too, so the entity must not read unavailable."""
    with _api(AsyncMock(return_value=_payload(("48",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    state = hass.states.get("sensor.p_za_firenze_10989_line_48")
    assert state.state == "unknown"
    assert state.attributes["wait_message"] == "ricalcolo"


async def test_failed_poll_keeps_the_dashboard_alive(hass):
    """A failed poll is reported, not acted on: readings age out instead."""
    payloads = [_payload(("19",)), CannotConnect("down")]
    with _api(AsyncMock(side_effect=payloads)):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        last_success = coordinator.last_update_success_time
        assert last_success is not None

        await coordinator.async_refresh()
        await hass.async_block_till_done()

        # A failed poll must not move the timestamp it failed to advance…
        assert coordinator.last_update_success is False
        assert coordinator.last_update_success_time == last_success

        # …nor blank a dashboard that showed correct times a minute ago.
        assert hass.states.get("sensor.p_za_firenze_10989").state == "P.za Firenze"
        assert hass.states.get("sensor.p_za_firenze_10989_line_19").state == "8"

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
    with _api(AsyncMock(return_value=_payload(("19",)))):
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


async def test_fast_mode_switch_makes_the_cadence_fast_and_back(hass):
    """The gate ships off, and a flip polls now instead of waiting out the tick.

    Waiting matters: the slow tick is already scheduled when the gate moves, so
    an automation that opens it as the person walks to the stop would otherwise
    sit out up to a full scan interval before the first fast poll.
    """
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        gate = "switch.p_za_firenze_10989_fast_mode"
        assert hass.states.get(gate).state == STATE_OFF
        assert coordinator.update_interval == timedelta(seconds=300)
        assert fetch.await_count == 1  # the entry's own first refresh

        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": gate}, blocking=True
        )

        assert fetch.await_count == 2
        assert hass.states.get(gate).state == STATE_ON
        assert coordinator.fast_mode_active is True
        assert coordinator.effective_scan_interval == 30
        interval = hass.states.get("sensor.p_za_firenze_10989_refresh_interval")
        assert interval.state == "30"
        stop = hass.states.get("sensor.p_za_firenze_10989")
        assert stop.attributes["fast_mode"] is True

        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": gate}, blocking=True
        )

        assert hass.states.get(gate).state == STATE_OFF
        assert coordinator.fast_mode_active is False
        assert coordinator.effective_scan_interval == 300


async def test_fast_mode_switch_restores_the_gate_without_polling(hass):
    """A restart must not close the gate, nor spend a call re-asserting it."""
    mock_restore_cache(hass, [State("switch.p_za_firenze_10989_fast_mode", STATE_ON)])

    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        assert hass.states.get("switch.p_za_firenze_10989_fast_mode").state == STATE_ON
        assert coordinator.fast_mode_active is True
        assert fetch.await_count == 1
        # The restored gate re-arms the tick the first refresh scheduled — the
        # switch applies it as it is added — and re-arming is not a fetch, so
        # the fast cadence is in force from the first second after a restart.
        assert coordinator.effective_scan_interval == 30


async def test_fast_mode_switch_stays_usable_while_polling_fails(hass):
    """The API being down is when the gate is reached for, so it cannot need it."""
    payloads = [_stop_data(), CannotConnect("down"), CannotConnect("down")]
    with _api(AsyncMock(side_effect=payloads)):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        await coordinator.async_refresh()
        await hass.async_block_till_done()
        assert coordinator.last_update_success is False

        gate = "switch.p_za_firenze_10989_fast_mode"
        assert hass.states.get(gate).state == STATE_OFF

        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": gate}, blocking=True
        )

        assert hass.states.get(gate).state == STATE_ON
        assert coordinator.fast_mode_active is True
        assert coordinator.effective_scan_interval == 30


async def test_device_links_to_the_giromilano_site(hass):
    """The device page gets a link home, since the payload has no stop URL."""
    with _api(AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert device.configuration_url == "https://giromilano.atm.it/"


async def test_device_is_named_after_the_stop_code_not_the_poi_code(hass):
    """Entity ids follow the stop's customer code, the one the site shows.

    The vendor's POI code (5328890 in this payload, an internal number no user
    ever sees) must not leak into the device name, or every entity id built from
    it becomes unrecognisable next to the stop code.
    """
    with _api(AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, entry.entry_id), entry.entry_id
    )
    assert device is not None
    assert device.name == "P.za Firenze [10989]"
    assert hass.states.get("sensor.p_za_firenze_10989").attributes["stop_code"] == "5328890"


async def test_line_sensors_are_named_after_the_line_alone(hass):
    """The device says which stop it is, so the entity must not say it again.

    Naming it after the stop used to label every line sensor
    "P.za Firenze [10989] P.za Firenze 19" in cards and the more-info dialog.
    """
    with _api(AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    entity = er.async_get(hass).async_get("sensor.p_za_firenze_10989_line_19")
    assert entity is not None
    assert entity.original_name == "Line 19"


async def test_fast_mode_switch_is_named_after_its_function(hass):
    """Automations find the gate by convention, so id and label are pinned."""
    with _api(AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registry = er.async_get(hass)
    gate = registry.async_get("switch.p_za_firenze_10989_fast_mode")
    assert gate is not None
    assert gate.original_name == "Fast mode"
    # One device per stop: the gate is a control of the stop, not a device of
    # its own, or the stop would be split across two cards.
    assert gate.device_id == registry.async_get("sensor.p_za_firenze_10989").device_id


async def test_every_sensor_carries_the_more_info_hook(hass):
    """Clicking any of them must open the stop view, not the attribute table."""
    with _api(AsyncMock(return_value=_payload(("19",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registered = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    # stop snapshot + last update + refresh interval + one departure sensor
    sensors = [entity for entity in registered if entity.domain == "sensor"]
    assert len(sensors) == 4
    for entity in sensors:
        state = hass.states.get(entity.entity_id)
        assert state.attributes[MORE_INFO_ATTRIBUTE] == MORE_INFO_ELEMENT


async def test_repeated_line_entries_create_a_single_sensor(hass):
    """The payload can repeat one line per direction; sensors are per key."""
    payload = _payload(("19",))
    payload["lines"].append(dict(payload["lines"][0]))

    with _api(AsyncMock(return_value=payload)):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registered = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    # The stop snapshot, the two diagnostics, one sensor for the duplicated
    # line, the two gates and the polling diagnostic.
    assert sorted(e.entity_id for e in registered) == [
        "binary_sensor.p_za_firenze_10989_polling_active",
        "sensor.p_za_firenze_10989",
        "sensor.p_za_firenze_10989_last_update",
        "sensor.p_za_firenze_10989_line_19",
        "sensor.p_za_firenze_10989_refresh_interval",
        "switch.p_za_firenze_10989_fast_mode",
        "switch.p_za_firenze_10989_polling",
    ]


async def test_next_departure_absent_while_the_forecast_is_recalculated(hass):
    """A stop whose only answer is "ricalcolo" has no departure to report."""
    with _api(AsyncMock(return_value=_payload(("48",)))):
        entry = _make_entry()
        entry.add_to_hass(hass)

        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    stop = hass.states.get("sensor.p_za_firenze_10989")
    assert stop.attributes["next_departure"] is None
    assert stop.attributes["summary"] == "48: ricalcolo"


#
# Fair use: the master gate, the daily window, and availability by data age.
#

POLLING_SWITCH = "switch.p_za_firenze_10989_polling"
POLLING_ACTIVE = "binary_sensor.p_za_firenze_10989_polling_active"
# A window the frozen clock is never inside, so a test about polling being
# parked cannot be rescued by an edge arriving mid-test.
PAUSED_WINDOW = {"poll_start": "01:00", "poll_until": "02:00"}


def _utc(hass) -> None:
    """Put the test clock on UTC, the zone every frozen time below is in.

    The test plugin hands each instance US/Pacific; freezing "12:00" then means
    12:00 in Los Angeles, and a window edge armed for "07:00" never lines up
    with a frozen "07:00 UTC". The frozen times in this module are all UTC,
    and the plugin restores the zone it found after each test. freezegun
    replaces the datetime class, so the tzinfo object comes from the module
    rather than the class — `datetime.UTC` would not exist under the freeze.
    """
    dt_util.set_default_time_zone(dt_util.UTC)


def _utc(hass) -> None:
    """Put the test clock on UTC, the zone every frozen time below is in.

    The test plugin hands each instance US/Pacific; freezing "12:00" then means
    12:00 in Los Angeles, and a window edge armed for "07:00" never lines up
    with a frozen "07:00 UTC". The frozen times in this module are all UTC,
    and the plugin restores the zone it found after each test. freezegun
    replaces the datetime class, so the tzinfo object comes from the module
    rather than the class — `datetime.UTC` would not exist under the freeze.
    """
    dt_util.set_default_time_zone(dt_util.UTC)


async def _advance(hass, delta: timedelta, *, through: timedelta = timedelta()) -> None:
    """Move the frozen clock on by `delta`, firing timers due within `through`.

    Two clocks are in play and both follow the freeze: `dt_util.utcnow()`,
    which the predicates read, and the event loop's, which freezegun also
    holds (it patches `time.monotonic`). A timer armed for "10 s from now"
    therefore sits 10 frozen seconds away, and `async_fire_time_changed` fires
    it when handed a moment past its own — the frozen one plus `through`, how
    far past the deadline the event should claim to be. Timers due later than
    that stay armed, which is what keeps "still fresh at 119 s" apart from
    "stale at 121".

    The deadline advances from the moment the entry's first refresh succeeded,
    because `dt_util.utcnow()` moves with every freeze: deltas accumulate from
    the reading, not from the decorator's frozen start. The freeze is entered
    before firing — a listener that runs during the fire reads availability
    with the new clock, which is the whole point of moving it.
    """
    freeze_time(dt_util.utcnow() + delta).start()
    async_fire_time_changed(hass, dt_util.utcnow() + through)
    await hass.async_block_till_done()


def test_window_predicate():
    """The window is half-open, wraps over midnight, and is absent by default."""
    day = (time(7, 0), time(23, 0))
    assert in_window(time(7, 0), day) is True  # the start is inside
    assert in_window(time(22, 59), day) is True
    assert in_window(time(23, 0), day) is False  # the end is not
    assert in_window(time(6, 59), day) is False

    night = (time(22, 0), time(6, 0))
    assert in_window(time(23, 30), night) is True
    assert in_window(time(5, 59), night) is True
    assert in_window(time(6, 0), night) is False
    assert in_window(time(12, 0), night) is False

    assert in_window(time(12, 0), None) is True  # no window: all day
    # Two identical times would otherwise mean "never poll", which nobody asks
    # for by typing the same time twice.
    assert in_window(time(12, 0), (time(9, 0), time(9, 0))) is True


def test_window_settings_are_read_defensively():
    """Settings edited by hand must not take the stop down with them."""
    assert parse_poll_window({CONF_POLL_START: "07:00", CONF_POLL_UNTIL: "23:00"}) == (
        time(7, 0),
        time(23, 0),
    )
    # A `datetime.time` survives in memory between the options flow and the
    # reload it triggers, before storage turns it into the string above.
    assert parse_poll_window({CONF_POLL_START: time(7, 0), CONF_POLL_UNTIL: "23:00"}) == (
        time(7, 0),
        time(23, 0),
    )
    # Half a window, or an unreadable half, means all day: a config typo must
    # not silently stop the stop from ever polling again.
    assert parse_poll_window({CONF_POLL_START: "07:00"}) is None
    assert parse_poll_window({CONF_POLL_START: "sept", CONF_POLL_UNTIL: "23:00"}) is None
    assert parse_poll_window({}) is None

    assert stale_after_seconds({}) == DEFAULT_STALE_AFTER
    assert stale_after_seconds({CONF_STALE_AFTER: 1}) == MIN_STALE_AFTER
    assert stale_after_seconds({CONF_STALE_AFTER: "junk"}) == DEFAULT_STALE_AFTER


@freeze_time("2026-09-18 12:00:00")
async def test_polling_switch_off_parks_the_pending_tick(hass):
    """A paused stop costs nothing, however long it stays paused."""
    _utc(hass)
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry()
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        coordinator = entry.runtime_data.coordinator
        assert coordinator.effective_scan_interval == 300

        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": POLLING_SWITCH}, blocking=True
        )
        await hass.async_block_till_done()

        assert coordinator.update_interval is None
        assert hass.states.get(POLLING_ACTIVE).state == STATE_OFF
        # Nothing is armed, so the diagnostic reports no interval rather than
        # a cadence that is not running.
        assert (
            hass.states.get("sensor.p_za_firenze_10989_refresh_interval").state
            == STATE_UNKNOWN
        )

        await _advance(hass, timedelta(hours=1))

        assert fetch.await_count == 1


@freeze_time("2026-09-18 12:00:00")
async def test_polling_switch_on_reads_the_stop_at_once(hass):
    """Opening the gate does not wait out the tick armed while it was shut."""
    _utc(hass)
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry()
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        await hass.services.async_call(
            "switch", "turn_off", {"entity_id": POLLING_SWITCH}, blocking=True
        )
        await hass.async_block_till_done()
        assert fetch.await_count == 1

        await hass.services.async_call(
            "switch", "turn_on", {"entity_id": POLLING_SWITCH}, blocking=True
        )
        await hass.async_block_till_done()

        assert fetch.await_count == 2
        assert entry.runtime_data.coordinator.effective_scan_interval == 300
        assert hass.states.get(POLLING_ACTIVE).state == STATE_ON


@freeze_time("2026-09-18 12:00:00")
async def test_polling_switch_restored_off_pauses_without_a_call(hass):
    """A stop switched off stays off across a restart, at no cost."""
    _utc(hass)
    mock_restore_cache(hass, [State(POLLING_SWITCH, STATE_OFF)])

    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry()
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # One call, and it is the entry's own first refresh — unavoidable, since
        # the restored switch does not exist until the platforms are set up.
        assert fetch.await_count == 1
        assert hass.states.get(POLLING_SWITCH).state == STATE_OFF
        assert entry.runtime_data.coordinator.update_interval is None

        await _advance(hass, timedelta(hours=2))

        assert fetch.await_count == 1


@freeze_time("2026-09-18 12:00:00")
async def test_reload_while_paused_stays_paused(hass):
    """An options change on a paused stop leaves it paused, and leaks no timer."""
    _utc(hass)
    mock_restore_cache(hass, [State(POLLING_SWITCH, STATE_OFF)])

    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry()
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        await hass.config_entries.async_reload(entry.entry_id)
        await hass.async_block_till_done()

        # The reload's own first refresh, and nothing on top of it.
        assert fetch.await_count == 2
        assert entry.runtime_data.coordinator.update_interval is None
        assert hass.states.get(POLLING_SWITCH).state == STATE_OFF


@freeze_time("2026-09-18 06:59:50")
async def test_window_opening_reads_the_stop(hass):
    """A stop outside its window is parked until the window opens."""
    _utc(hass)
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        # A cadence longer than the test's window, so the only tick in play is
        # the one the edge itself asks for.
        entry = _make_entry(poll_start="07:00", poll_until="09:00", scan_interval=7200)
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert fetch.await_count == 1  # the entry's own first refresh
        assert entry.runtime_data.coordinator.update_interval is None
        assert hass.states.get(POLLING_ACTIVE).state == STATE_OFF
        assert hass.states.get(POLLING_ACTIVE).attributes["in_poll_window"] is False

        await _advance(hass, timedelta(seconds=10), through=timedelta(minutes=1))

        assert fetch.await_count == 2
        assert entry.runtime_data.coordinator.effective_scan_interval == 7200
        active = hass.states.get(POLLING_ACTIVE)
        assert active.state == STATE_ON
        assert active.attributes["poll_window_start"] == "07:00"
        assert active.attributes["poll_window_until"] == "09:00"
        assert active.attributes["in_poll_window"] is True


@freeze_time("2026-09-18 08:59:50")
async def test_window_closing_parks_the_stop_again(hass):
    """The closing edge stops polling without spending a call to do it."""
    _utc(hass)
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry(poll_start="07:00", poll_until="09:00", scan_interval=7200)
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert fetch.await_count == 1
        assert entry.runtime_data.coordinator.effective_scan_interval == 7200

        await _advance(hass, timedelta(seconds=10), through=timedelta(minutes=1))

        assert entry.runtime_data.coordinator.update_interval is None
        assert fetch.await_count == 1


@freeze_time("2026-09-18 23:30:00")
async def test_a_stop_outside_its_window_is_not_polled(hass):
    """The window is the whole point: no calls at night, whatever the switch."""
    _utc(hass)
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry(poll_start="07:00", poll_until="23:00")
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        for _ in range(8):  # 23:30 through 03:30
            await _advance(hass, timedelta(minutes=30))

        assert fetch.await_count == 1


@freeze_time("2026-09-18 12:00:00")
async def test_data_ages_out_while_the_stop_is_paused(hass):
    """Paused readings stay readable until they are too old to be believed."""
    _utc(hass)
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry(**PAUSED_WINDOW, stale_after=120)
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        assert hass.states.get("sensor.p_za_firenze_10989_line_19").state == "8"

        # Fresh at 119 s: the expiry timer sits at +120 and must not have fired.
        await _advance(hass, timedelta(seconds=119))
        assert hass.states.get("sensor.p_za_firenze_10989_line_19").state == "8"

        # Stale at 121: the timer fires, and every data entity re-reads its
        # availability and drops out.
        await _advance(hass, timedelta(seconds=2), through=timedelta(seconds=1))

        assert hass.states.get("sensor.p_za_firenze_10989").state == STATE_UNAVAILABLE
        assert (
            hass.states.get("sensor.p_za_firenze_10989_line_19").state
            == STATE_UNAVAILABLE
        )
        # The diagnostics stay readable: they are what says the pause is a
        # pause rather than an outage.
        assert hass.states.get(POLLING_ACTIVE).state == STATE_OFF
        assert hass.states.get("sensor.p_za_firenze_10989_last_update").state != (
            STATE_UNAVAILABLE
        )
        assert (
            hass.states.get("sensor.p_za_firenze_10989_refresh_interval").state
            == STATE_UNKNOWN
        )


@freeze_time("2026-09-18 12:00:00")
async def test_a_forced_read_works_while_paused(hass):
    """A refresh asked for by hand fetches, and does not quietly resume polling."""
    _utc(hass)
    assert await async_setup_component(hass, "homeassistant", {})
    fetch = AsyncMock(return_value=_stop_data())
    with _api(fetch):
        entry = _make_entry(**PAUSED_WINDOW)
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        assert fetch.await_count == 1

        await hass.services.async_call(
            "homeassistant",
            "update_entity",
            {"entity_id": "sensor.p_za_firenze_10989_last_update"},
            blocking=True,
        )
        await hass.async_block_till_done()

        assert fetch.await_count == 2
        # Still paused, and still showing what the forced read brought back.
        assert entry.runtime_data.coordinator.update_interval is None
        assert hass.states.get(POLLING_ACTIVE).state == STATE_OFF
        assert hass.states.get("sensor.p_za_firenze_10989_line_19").state == "8"


async def test_polling_active_binary_sensor_is_a_running_diagnostic(hass):
    """The one entity that must never go away with the data it explains."""
    with _api(AsyncMock(return_value=_stop_data())):
        entry = _make_entry()
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    registry = er.async_get(hass)
    entity = registry.async_get(POLLING_ACTIVE)
    assert entity.original_device_class is BinarySensorDeviceClass.RUNNING
    assert entity.entity_category is EntityCategory.DIAGNOSTIC
    # On the stop's device, like every other entity of this entry.
    assert entity.device_id == registry.async_get("sensor.p_za_firenze_10989").device_id

    state = hass.states.get(POLLING_ACTIVE)
    assert state.state == STATE_ON
    assert state.attributes["polling_enabled"] is True
    assert state.attributes["in_poll_window"] is True
    assert state.attributes["poll_window_start"] is None
    assert state.attributes["poll_window_until"] is None


async def test_line_direction_is_reported_as_a_destination(hass):
    """ATM's 0/1 direction says nothing; the terminus it stands for does."""
    terminus = AsyncMock(return_value=TERMINUS)
    with patch.multiple(
        GiromilanoClient,
        get_stop_data=AsyncMock(return_value=_stop_data()),
        get_journey_destination=terminus,
    ):
        entry = _make_entry()
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

        # Resolved once per setup, never once per poll: a journey pattern does
        # not change between two readings.
        await entry.runtime_data.coordinator.async_refresh()
        await hass.async_block_till_done()

    assert terminus.await_count == 1

    line = hass.states.get("sensor.p_za_firenze_10989_line_19")
    assert line.attributes["direction"] == "1"
    assert line.attributes["destination"] == TERMINUS

    stop = hass.states.get("sensor.p_za_firenze_10989")
    assert stop.attributes["lines_data"][0]["destination"] == TERMINUS
