"""Unit tests for the GiromilanoClient transport and mapping logic."""

import httpx2
import pytest

from custom_components.giromilano.client import (
    BROWSER_HEADERS,
    CannotConnect,
    GiromilanoClient,
)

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


def make_client(cookie=None, handler=None):
    """A client on a mock transport; every request is captured on .captured."""
    captured: list[httpx2.Request] = []

    def default_handler(request: httpx2.Request) -> httpx2.Response:
        if "/tpl/stops/search/" in request.url.path:
            return httpx2.Response(200, json=STOP_SEARCH_RESPONSE)
        return httpx2.Response(200, json=STOP_DATA_RESPONSE)

    def wrapper(request: httpx2.Request) -> httpx2.Response:
        captured.append(request)
        return (handler or default_handler)(request)

    client = GiromilanoClient(
        cookie, httpx2.AsyncClient(transport=httpx2.MockTransport(wrapper))
    )
    client.captured = captured
    return client


async def test_search_stops_maps_fields():
    """Search results expose the fields the config flow and sensors rely on."""
    client = make_client()
    results = await client.search_stops("cadorna")
    await client.async_close()

    assert len(results) == 1
    stop = results[0]
    assert stop["customerCode"] == "-51"
    assert stop["description"] == "Cadorna FN Triennale M1"
    assert stop["address"] == "P.le Cadorna"
    assert stop["lines"] == ["-1"]
    assert stop["location"] == {"lat": 45.468013861987323, "lon": 9.17593475729466}


async def test_search_query_is_url_quoted():
    """Spaces (and other unsafe chars) in the query are percent-encoded."""
    client = make_client()
    await client.search_stops("p.za firenze")
    await client.async_close()

    (request,) = client.captured
    assert str(request.url).endswith("/tpl/stops/search/p.za%20firenze")


async def test_stop_code_is_url_quoted():
    """Unsafe chars in the code are percent-encoded: it stays one segment."""
    client = make_client()
    await client.get_stop_data("10989/../../admin")
    await client.async_close()

    (request,) = client.captured
    assert str(request.url).endswith("/geodata/pois/stops/10989%2F..%2F..%2Fadmin")


async def test_headers_look_like_a_browser_and_cookie_is_optional():
    """Requests carry the browser camouflage; the cookie only when set."""
    anonymous = make_client()
    await anonymous.search_stops("cadorna")
    (request,) = anonymous.captured
    await anonymous.async_close()

    assert "Cookie" not in request.headers
    for key, value in BROWSER_HEADERS.items():
        assert request.headers[key] == value

    with_cookie = make_client(cookie="ak_bmsc=abc; bm_sz=xyz")
    await with_cookie.search_stops("cadorna")
    (request,) = with_cookie.captured
    await with_cookie.async_close()

    assert request.headers["Cookie"] == "ak_bmsc=abc; bm_sz=xyz"


async def test_search_404_means_no_results():
    """The search endpoint answers 404 for no matches: not an error."""
    client = make_client(handler=lambda request: httpx2.Response(404, text="Not Found"))
    assert await client.search_stops("nowhere") == []
    await client.async_close()


async def test_get_stop_data_maps_fields():
    """Line payloads keep journey pattern and bulletins for sensors."""
    client = make_client()
    data = await client.get_stop_data("10989")
    await client.async_close()

    assert data["stop_info"]["customer_code"] == "10989"
    assert data["stop_info"]["location"] == {
        "lat": 45.488520021312418,
        "lon": 9.1563422307110454,
    }

    (line,) = data["lines"]
    assert line["line_code"] == "19"
    assert line["direction"] == "1"
    assert line["wait_message"] == "8 min"
    assert line["journey_pattern_id"] == "19_1"

    (bulletin,) = line["traffic_bulletins"]
    assert bulletin["title"] == "Test Bulletin"
    assert bulletin["expiration_date"] == "2025-09-14T21:55:00Z"


async def test_http_error_status_maps_to_cannot_connect():
    """A blocked/failed HTTP status surfaces as CannotConnect."""
    client = make_client(handler=lambda request: httpx2.Response(403, text="Denied"))
    with pytest.raises(CannotConnect):
        await client.get_stop_data("10989")
    await client.async_close()


async def test_transport_error_maps_to_cannot_connect():
    """Network-level failures surface as CannotConnect."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ConnectError("boom")

    client = make_client(handler=handler)
    with pytest.raises(CannotConnect):
        await client.get_stop_data("10989")
    await client.async_close()


async def test_timeout_maps_to_cannot_connect():
    """Timeouts surface as CannotConnect."""

    def handler(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("too slow")

    client = make_client(handler=handler)
    with pytest.raises(CannotConnect):
        await client.search_stops("cadorna")
    await client.async_close()


async def test_async_close_is_idempotent():
    """Closing twice is safe and releases the underlying client."""
    client = make_client()
    await client.search_stops("cadorna")
    await client.async_close()
    await client.async_close()
    assert client._client is None