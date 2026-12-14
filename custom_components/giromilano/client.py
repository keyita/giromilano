"""HTTP client for GiroMilano ATM calls.

All external calls are centralized here to allow unit testing.

The API sits behind an Akamai edge that rejects plain HTTP/1.1 clients,
so requests are made over HTTP/2 with browser-like headers. No cookie
is required: anonymous requests pass as long as they look like browser
traffic. A cookie can still be supplied as a fallback for entries
configured with one, or if anonymous access ever gets blocked.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote

import httpx2

from .const import REQUEST_TIMEOUT

BASE = "https://giromilano.atm.it/proxy.tpportal/api/tpPortal"

_LOGGER = logging.getLogger(__name__)

# The Akamai edge blocks requests that do not look like browser traffic:
# HTTP/2 plus this full set of headers is what was verified to pass.
BROWSER_HEADERS: dict[str, str] = {
    "accept": "application/json, text/plain, */*",
    "accept-language": "en-US,en;q=0.5",
    "referer": "https://giromilano.atm.it/",
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "user-agent": (
        "Mozilla/5.0 (X11; Linux x86_64; rv:134.0) Gecko/20100101 Firefox/134.0"
    ),
}


class CannotConnect(Exception):
    """Raised when the API cannot be reached or returns an error."""


class GiromilanoClient:
    """Async client for GiroMilano/ATM."""

    def __init__(
        self,
        cookie_token: str | None = None,
        client: httpx2.AsyncClient | None = None,
    ) -> None:
        """Store the optional fallback cookie and optional prebuilt client."""
        self.cookie_token = cookie_token
        self._client = client

    @property
    def client(self) -> httpx2.AsyncClient:
        """Return the HTTP/2 client, creating one lazily on first use."""
        if self._client is None:
            self._client = httpx2.AsyncClient(http2=True, timeout=REQUEST_TIMEOUT)
        return self._client

    def _headers(self) -> dict[str, str]:
        """Return browser-like headers; the cookie rides along when set."""
        headers = dict(BROWSER_HEADERS)
        if self.cookie_token:
            headers["Cookie"] = self.cookie_token
        return headers

    async def _request_json(self, url: str, *, allow_404: bool = False) -> Any:
        """Perform a GET and parse JSON, mapping transport errors to CannotConnect.

        A 404 maps to None when allowed: the search endpoint uses it to
        signal that a query matched nothing, which is not a failure.
        """
        try:
            resp = await self.client.get(url, headers=self._headers())
            if allow_404 and resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.json()
        except httpx2.HTTPError as err:
            raise CannotConnect(f"Error requesting {url}: {err}") from err

    async def async_close(self) -> None:
        """Close the underlying HTTP client; safe to call repeatedly."""
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def search_stops(self, query: str) -> list[dict[str, Any]]:
        """Search stops by query; no matches is an empty list, not an error."""
        stops = await self._request_json(
            f"{BASE}/tpl/stops/search/{quote(query, safe='')}",
            allow_404=True,
        )

        results = []
        for stop in stops or []:
            lines = []
            for line_info in stop.get("Lines", []):
                if line_info.get("Line") and line_info["Line"].get("LineCode"):
                    lines.append(line_info["Line"]["LineCode"])

            results.append(
                {
                    "customerCode": stop.get("CustomerCode"),
                    "description": stop.get("Description"),
                    "address": stop.get("Address"),
                    "lines": lines,
                    "location": {
                        "lat": stop.get("Location", {}).get("Y"),
                        "lon": stop.get("Location", {}).get("X"),
                    }
                    if "Location" in stop
                    else None,
                    "municipality": stop.get("Municipality"),
                }
            )
        return results

    async def get_stop_data(self, stop_customer_code: str) -> dict[str, Any]:
        """Get realtime info for a stop: all lines at the stop in one call.

        Returns a dictionary with:
        - stop_info: basic stop information
        - lines: list of lines with wait times and traffic bulletins
        - traffic_bulletins: consolidated list of all traffic bulletins
        """
        data = await self._request_json(
            f"{BASE}/geodata/pois/stops/{quote(stop_customer_code, safe='')}"
        )

        stop_info = {
            "code": data.get("Code"),
            "description": data.get("Description"),
            "customer_code": data.get("CustomerCode"),
            "address": data.get("Address"),
            "municipality": data.get("Municipality"),
            "location": {
                "lat": data.get("Location", {}).get("Y"),
                "lon": data.get("Location", {}).get("X"),
            }
            if "Location" in data
            else None,
        }

        lines = []
        all_bulletins = []

        for line_data in data.get("Lines", []):
            line_info = line_data.get("Line", {})

            bulletins = []
            for bulletin in line_data.get("TrafficBulletins", []):
                bulletin_info = {
                    "title": bulletin.get("Title"),
                    "body": bulletin.get("Body"),
                    "publication_date": bulletin.get("PublicationDate"),
                    "expiration_date": bulletin.get(
                        "ExpirationaDate"
                    ),  # API has a typo 'Expirationa'
                }
                bulletins.append(bulletin_info)
                all_bulletins.append(bulletin_info)

            lines.append(
                {
                    "line_id": line_info.get("LineId"),
                    "line_code": line_info.get("LineCode"),
                    "line_description": line_info.get("LineDescription"),
                    "direction": line_data.get("Direction"),
                    "wait_message": line_data.get("WaitMessage"),
                    "journey_pattern_id": line_data.get("JourneyPatternId"),
                    # BookletUrl is already an absolute link to the line's PDF
                    # timetable; the Links[Rel=timetable] Href is relative and
                    # its base is unverified, so it is deliberately ignored.
                    "timetable_url": line_data.get("BookletUrl"),
                    "traffic_bulletins": bulletins,
                }
            )

        return {
            "stop_info": stop_info,
            "lines": lines,
            "traffic_bulletins": all_bulletins,
        }

    async def get_journey_destination(self, journey_pattern_id: str) -> str | None:
        """Where a journey pattern ends: its last stop, for one (line, direction).

        The stop payload carries only ``Direction`` as 0/1, a code with no
        human meaning, and the line's description lists the route's two termini
        in a free-form string ("N57 - Quarto Oggiaro - Cairoli M1"), so neither
        can be read as a headsign. The pattern's own stop list is ordered, and
        its last entry is where the vehicle is going.

        The payload is fetched once per entry setup, never per poll, and it is
        allowed to fail: a pattern the API does not know (some lines answer 404)
        simply has no destination.

        A body that is not JSON — an edge interstitial served with a 200 — is
        treated the same way. This call only decorates other data, and failing
        it must not cost the user an integration that polls perfectly well.
        """
        path = quote(journey_pattern_id, safe="")
        try:
            pattern = await self._request_json(f"{BASE}/tpl/journeyPatterns/{path}")
        except (CannotConnect, ValueError) as err:
            _LOGGER.debug("No destination for %s: %s", journey_pattern_id, err)
            return None

        stops = (pattern or {}).get("Stops") or []
        last = stops[-1].get("Description") if stops else None
        return last
