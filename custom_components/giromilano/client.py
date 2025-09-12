"""HTTP client for Giromilano ATM calls.

All external calls are centralized here to allow unit testing.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

import aiohttp
from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

BASE = "https://giromilano.atm.it/proxy.tpportal/api/tpPortal"  # <- replace with actual API endpoint

class GiromilanoClient:
    """Async client for Giromilano/ATM."""

    def __init__(self, hass: HomeAssistant, cookie_token: str):
        self.hass = hass
        self._session: Optional[aiohttp.ClientSession] = None
        self.cookie_token = cookie_token
        self._search_cache = {}  # Cache for search results
        self._stop_cache = {}    # Cache for stop data
        self._cache_time = 20    # Cache time in seconds

    @property
    def session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession()
        return self._session

    def _headers(self) -> Dict[str, str]:
        """Return headers for API requests."""
        headers = {
            "dnt": "1",
            "referer": "https://giromilano.atm.it/",
            "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:134.0) Gecko/20100101 Firefox/134.0",
            "accept-language": "en-US,en;q=0.5",
            "accept-encoding": "gzip, deflate, br, zstd",
            "connection": "keep-alive",
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "priority": "u=0",
            "pragma": "no-cache",
            "cache-control": "no-cache",
            "accept": "application/json",
            "Cookie": self.cookie_token
        }
        return headers

    async def close(self) -> None:
        if self._session:
            await self._session.close()
            self._session = None

    async def search_stops(self, query: str) -> List[Dict[str, Any]]:
        """Search stops by query with caching."""
        # Check cache first
        cache_key = query.lower().strip()
        now = asyncio.get_event_loop().time()
        
        if cache_key in self._search_cache:
            cache_time, cache_data = self._search_cache[cache_key]
            if now - cache_time < self._cache_time:
                _LOGGER.debug("Using cached search results for %s", query)
                return cache_data
        
        # Perform API call if not in cache or cache expired
        results = await self._search_stops_api(query)
        
        # Update cache
        self._search_cache[cache_key] = (now, results)
        
        return results
        
    async def _search_stops_api(self, query: str) -> List[Dict[str, Any]]:
        """Actual API call for searching stops."""
        url = f"{BASE}/tpl/stops/search/{query}"
        async with self.session.get(url, headers=self._headers()) as resp:
            resp.raise_for_status()
            stops = await resp.json()
        
        # Map the API response to our expected format
        results = []
        for stop in stops:
            # Extract line codes from the nested structure
            lines = []
            for line_info in stop.get("Lines", []):
                if line_info.get("Line") and line_info["Line"].get("LineCode"):
                    lines.append(line_info["Line"]["LineCode"])
            
            # Create normalized stop record
            results.append({
                "customerCode": stop.get("CustomerCode"),
                "description": stop.get("Description"),
                "address": stop.get("Address"),
                "lines": lines,
                "location": {
                    "lat": stop.get("Location", {}).get("Y"),
                    "lon": stop.get("Location", {}).get("X")
                } if "Location" in stop else None,
                "municipality": stop.get("Municipality"),
                "code": stop.get("Code")
            })
        return results

    async def get_stop_data(self, stop_customer_code: str) -> Dict[str, Any]:
        """Get realtime info for a stop. Returns detailed stop data with lines and wait times.
        
        Returns a dictionary with:
        - stop_info: basic stop information
        - lines: list of lines with wait times and traffic bulletins
        - traffic_bulletins: consolidated list of all traffic bulletins
        """
        url = f"{BASE}/geodata/pois/stops/{stop_customer_code}"
        async with self.session.get(url, headers=self._headers()) as resp:
            resp.raise_for_status()
            data = await resp.json()
        
        # Extract basic stop information
        stop_info = {
            "code": data.get("Code"),
            "description": data.get("Description"),
            "customer_code": data.get("CustomerCode"),
            "address": data.get("Address"),
            "municipality": data.get("Municipality"),
            "location": {
                "lat": data.get("Location", {}).get("Y"),
                "lon": data.get("Location", {}).get("X")
            } if "Location" in data else None
        }
        
        # Extract lines with wait times and traffic bulletins
        lines = []
        all_bulletins = []
        
        for line_data in data.get("Lines", []):
            line_info = line_data.get("Line", {})
            
            # Extract bulletins for this line
            bulletins = []
            for bulletin in line_data.get("TrafficBulletins", []):
                bulletin_info = {
                    "title": bulletin.get("Title"),
                    "body": bulletin.get("Body"),
                    "publication_date": bulletin.get("PublicationDate"),
                    "expiration_date": bulletin.get("ExpirationaDate")  # Note: API has a typo 'Expirationa'
                }
                bulletins.append(bulletin_info)
                all_bulletins.append(bulletin_info)
            
            # Add line details to results
            lines.append({
                "line_id": line_info.get("LineId"),
                "line_code": line_info.get("LineCode"),
                "line_description": line_info.get("LineDescription"),
                "direction": line_data.get("Direction"),
                "wait_message": line_data.get("WaitMessage"),
                "journey_pattern_id": line_data.get("JourneyPatternId"),
                "traffic_bulletins": bulletins
            })
        
        return {
            "stop_info": stop_info,
            "lines": lines,
            "traffic_bulletins": all_bulletins,
            "raw": data
        }

