"""Zone creation for GiroMilano ATM stops.

Zones are storage-managed by the zone component in current HA: there is no
per-entry zone platform to forward to. When the entry opts in, we register a
zone in the zone component's storage collection; it behaves like a
user-created zone (editable and deletable from the UI), which matches the
"deletion is always explicit" rule.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_CREATE_ZONE,
    CONF_STOP_DESCRIPTION,
    DEFAULT_ZONE_RADIUS,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities=None,
) -> bool:
    """Register the stop zone in the zone storage collection when opted in."""
    if not entry.data.get(CONF_CREATE_ZONE, False):
        return True

    # The zone domain must be running for its storage collection to exist.
    if "zone" not in hass.config.components:
        from homeassistant.setup import async_setup_component

        await async_setup_component(hass, "zone", {})

    stop_info = (entry.runtime_data.coordinator.data or {}).get("stop_info", {})
    location = stop_info.get("location") or {}
    if location.get("lat") is None or location.get("lon") is None:
        _LOGGER.warning(
            "Zone requested for %s but the stop has no coordinates",
            entry.data.get(CONF_STOP_DESCRIPTION),
        )
        return True

    zone_name = f"ATM {entry.data[CONF_STOP_DESCRIPTION]}"
    if _zone_exists(hass, zone_name):
        return True

    await _create_zone(hass, zone_name, location["lat"], location["lon"])
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Keep the zone when the entry unloads; deletion stays explicit."""
    return True


def _zone_exists(hass: HomeAssistant, zone_name: str) -> bool:
    """Check current states for an existing zone with this friendly name."""
    for state in hass.states.async_all("zone"):
        if state.attributes.get("friendly_name") == zone_name:
            return True
    return False


async def _create_zone(
    hass: HomeAssistant,
    zone_name: str,
    latitude: float,
    longitude: float,
) -> None:
    """Create the zone through the zone component's storage collection."""
    from homeassistant.components.zone import DATA_ZONE

    # No public create API exists (zone.__all__ exports query helpers only);
    # hass.data[DATA_ZONE].storage_collection is the same persistence path
    # the zone UI uses. Private-key coupling: re-check on HA upgrades.
    collection = hass.data[DATA_ZONE].storage_collection
    await collection.async_create_item(
        {
            "name": zone_name,
            "latitude": latitude,
            "longitude": longitude,
            "radius": DEFAULT_ZONE_RADIUS,
            "icon": "mdi:bus-stop",
        }
    )
