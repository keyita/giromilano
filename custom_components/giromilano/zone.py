"""Zone platform for GiroMilano ATM integration."""
from __future__ import annotations

import logging

from homeassistant.components.zone import Zone
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_LATITUDE, ATTR_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_CREATE_ZONE,
    CONF_STOP_DESCRIPTION,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up zone for GiroMilano ATM based on config entry."""
    # Check if zone should be created
    if not entry.data.get(CONF_CREATE_ZONE, False):
        return
    
    # Get coordinator data
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    await coordinator.async_config_entry_first_refresh()
    
    # Get stop data
    stop_data = coordinator.data
    
    if not stop_data or "stop_info" not in stop_data:
        _LOGGER.error("No stop data found for zone creation")
        return
    
    # Check if location data is available
    stop_info = stop_data["stop_info"]
    if not stop_info.get("location"):
        _LOGGER.error("No location data available for zone creation")
        return
    
    # Create zone entity
    zone = GiromilanoZone(
        entry=entry,
        stop_info=stop_info,
    )
    
    async_add_entities([zone])


class GiromilanoZone(Zone):
    """Representation of a Zone for GiroMilano ATM stop."""

    def __init__(
        self,
        entry: ConfigEntry,
        stop_info: dict,
    ) -> None:
        """Initialize the zone."""
        location = stop_info.get("location", {})
        latitude = location.get("lat")
        longitude = location.get("lon")
        
        stop_description = entry.data[CONF_STOP_DESCRIPTION]
        
        super().__init__(
            name=f"ATM {stop_description}",
            latitude=latitude,
            longitude=longitude,
            radius=100,  # Default radius in meters
            icon="mdi:bus-stop",
        )
        
        self._attr_unique_id = f"{entry.entry_id}_zone"
