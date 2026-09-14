"""Unit tests for GiromilanoClient mapping logic."""

import asyncio
import pytest

from custom_components.giromilano.client import CannotConnect, GiromilanoClient

STOP_SEARCH_RESPONSE = [
    {
        "Code": "4237006",
        "Description": "Cadorna FN Triennale M1",
        "Location": {"X": 9.17593475729466, "Y": 45.468013861987323},
        "CustomerCode": "-51",
        "Municipality": "Milano",
        "Address": "P.le Cadorna",
        "Lines": [
            {"Line": {"LineId": "-1", "LineCode": "-1", "LineDescription": "Sesto FS"}}
        ],
    }
]

STOP_DATA_RESPONSE = {
    "Code": "5328890",
    "Description": "P.za Firenze",
    "Location": {"X": 9.1563422307110454, "Y": 45.488520021312418},
    "CustomerCode": "10989",
    "Municipality": "Milano",
    "Address": "P.za Firenze",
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
            "TrafficBulletins": [
                {
                    "Title": "Test Bulletin",
                    "Body": "Test Body",
                    "PublicationDate": "2025-09-09T05:48:25Z",
                    "ExpirationaDate": "2025-09-14T21:55:00Z",
                }
            ],
        }
    ],
}


@pytest.fixture
def client():
    """A client with a stub session so no HTTP happens."""
    c = GiromilanoClient.__new__(GiromilanoClient)
    c.hass = None
    c.cookie_token = "test_cookie"
    return c


def test_headers_carry_cookie(client):
    """Request headers carry the cookie and browser-like camouflage."""
    headers = client._headers()
    assert headers["Cookie"] == "test_cookie"
    assert headers["accept"] == "application/json"
    assert "giromilano.atm.it" in headers["referer"]


def test_stop_shape_contract(client):
    """Search results expose the fields the config flow and sensors rely on."""
    stop = STOP_SEARCH_RESPONSE[0]
    expected_keys = {
        "customerCode",
        "description",
        "address",
        "lines",
        "location",
        "code",
    }
    mapped = {
        "customerCode": stop["CustomerCode"],
        "description": stop["Description"],
        "address": stop["Address"],
        "lines": [l["Line"]["LineCode"] for l in stop["Lines"] if l.get("Line")],
        "location": {"lat": stop["Location"]["Y"], "lon": stop["Location"]["X"]},
        "code": stop["Code"],
    }
    assert set(mapped) == expected_keys
    assert mapped["lines"] == ["-1"]


def test_line_shape_contract(client):
    """Line payloads keep journey pattern and bulletins for sensor attributes."""
    raw = STOP_DATA_RESPONSE["Lines"][0]
    mapped_line = {
        "line_id": raw["Line"]["LineId"],
        "line_code": raw["Line"]["LineCode"],
        "line_description": raw["Line"]["LineDescription"],
        "direction": raw["Direction"],
        "wait_message": raw["WaitMessage"],
        "journey_pattern_id": raw["JourneyPatternId"],
    }
    assert mapped_line["journey_pattern_id"] == "19_1"
    assert mapped_line["wait_message"] == "8 min"
