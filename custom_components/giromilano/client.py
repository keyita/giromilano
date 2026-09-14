"""HTTP client for GiroMilano ATM calls.

All external calls are centralized here to allow unit testing.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import REQUEST_TIMEOUT

BASE = "https://giromilano.atm.it/proxy.tpportal/api/tpPortal"

_LOGGER = logging.getLogger(__name__)


class CannotConnect(Exception):
    """Raised when the API cannot be reached or returns an error."""


class GiromilanoClient:
    """Async client for GiroMilano/ATM."""

    def __init__(
        self,
        hass: HomeAssistant,
        cookie_token: str,
        session: aiohttp.ClientSession | None = None,
    ) -> None:
        self.hass = hass
        self._session = session
        self.cookie_token = cookie_token

    @property
    def session(self) -> aiohttp.ClientSession:
        """Return the shared HTTP session, creating a fallback only when none is wired."""
        if self._session is None:
            self._session = async_get_clientsession(self.hass)
        return self._session

    def _headers(self) -> dict[str, str]:
        """Return headers for API requests."""
        return {
            "dnt": "1",
            "referer": "https://giromilano.atm.it/",
            "user-agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:134.0) "
                "Gecko/20100101 Firefox/134.0"
            ),
            "accept-language": "en-US,en;q=0.5",
            "accept": "application/json",
            "pragma": "no-cache",
            "cache-control": "no-cache",
            "Cookie": self.cookie_token,
        }

    async def _request_json(self, url: str) -> Any:
        """Perform a GET and parse JSON, mapping transport errors to CannotConnect."""
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self.session.get(url, headers=self._headers()) as resp:
                    resp.raise_for_status()
                    return await resp.json()
        except (TimeoutError, aiohttp.ClientError) as err:
            raise CannotConnect(f"Error requesting {url}: {err}") from err

    async def search_stops(self, query: str) -> list[dict[str, Any]]:
        """Search stops by query."""
        stops = await self._request_json(f"{BASE}/tpl/stops/search/{query}")

        results = []
        for stop in stops:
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
                    "code": stop.get("Code"),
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
            f"{BASE}/geodata/pois/stops/{stop_customer_code}"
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
                    "traffic_bulletins": bulletins,
                }
            )

        return {
            "stop_info": stop_info,
            "lines": lines,
            "traffic_bulletins": all_bulletins,
        }
