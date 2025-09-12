"""The GiroMilano ATM integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.entity_registry import async_get as async_get_entity_registry
from homeassistant.components.zone import DOMAIN as ZONE_DOMAIN

from .const import (
    CONF_COOKIE,
    CONF_CREATE_ZONE,
    CONF_ENABLE_FAST_UPDATE_ENTITY,
    CONF_ENABLE_UPDATE_ENTITY,
    CONF_FAST_SCAN_INTERVAL,
    CONF_SCAN_INTERVAL,
    CONF_STOP_DESCRIPTION,
    CONF_STOP_CUSTOMER_CODE,
    DEFAULT_FAST_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .client import GiromilanoClient

PLATFORMS = [Platform.SENSOR]
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up GiroMilano ATM from a config entry."""
    cookie = entry.data[CONF_COOKIE]
    
    # Initialize client
    client = GiromilanoClient(hass, cookie)
    
    # Create update coordinator
    scan_interval = entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
    
    # Create coordinator for this entry
    coordinator = GiromilanoUpdateCoordinator(
        hass,
        client=client,
        entry=entry,
    )
    
    # Store coordinator and client
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "client": client,
    }
    
    # Initial data fetch
    await coordinator.async_config_entry_first_refresh()
    
    # Forward to sensor platform
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    
    # If configured, create zone using the zone service
    if entry.data.get(CONF_CREATE_ZONE, False):
        stop_data = coordinator.data
        if stop_data and "stop_info" in stop_data:
            stop_info = stop_data["stop_info"]
            if stop_info.get("location"):
                location = stop_info["location"]
                stop_description = entry.data.get(CONF_STOP_DESCRIPTION, "Unknown Stop")
                stop_id = entry.data.get(CONF_STOP_CUSTOMER_CODE, "unknown")
                
                # Create zone using the zone service
                zone_data = {
                    "name": f"ATM {stop_description}",
                    "latitude": location.get("lat"),
                    "longitude": location.get("lon"),
                    "radius": 100,
                    "icon": "mdi:bus-stop",
                    "passive": False
                }
                
                # Generate a unique ID for the zone
                zone_unique_id = f"{DOMAIN}_{stop_id}_zone"
                
                # Call service to create zone
                service_data = dict(zone_data)
                
                try:
                    await hass.services.async_call(
                        ZONE_DOMAIN, 
                        "create", 
                        service_data,
                        blocking=True
                    )
                    _LOGGER.debug("Created zone for stop %s", stop_description)
                except Exception as e:
                    _LOGGER.error("Failed to create zone: %s", e)
    
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    
    if unload_ok:
        # Close client session
        client = hass.data[DOMAIN][entry.entry_id]["client"]
        await client.close()
        hass.data[DOMAIN].pop(entry.entry_id)
    
    return unload_ok


class GiromilanoUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching data from the API."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: GiromilanoClient,
        entry: ConfigEntry,
    ) -> None:
        """Initialize."""
        self.client = client
        self.entry = entry
        self.stop_customer_code = entry.data["customer_code"]
        
        # Get update intervals from config
        self.scan_interval = entry.data.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        self.fast_scan_interval = entry.data.get(CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL)
        self.enable_update_entity = entry.data.get(CONF_ENABLE_UPDATE_ENTITY)
        self.enable_fast_update_entity = entry.data.get(CONF_ENABLE_FAST_UPDATE_ENTITY)
        
        # Start with regular scan interval
        update_interval = timedelta(seconds=self.scan_interval)
        
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{self.stop_customer_code}",
            update_interval=update_interval,
        )

    async def _async_update_data(self):
        """Update data via API."""
        # Check if updates are enabled
        if self.enable_update_entity:
            state = self.hass.states.get(self.enable_update_entity)
            if state and state.state.lower() not in ("on", "true", "home"):
                _LOGGER.debug("Updates disabled by entity %s", self.enable_update_entity)
                return self.data if self.data else {}
        
        # Determine scan interval (fast or regular)
        current_interval = self.scan_interval
        if self.enable_fast_update_entity:
            state = self.hass.states.get(self.enable_fast_update_entity)
            if state and state.state.lower() in ("on", "true", "home"):
                current_interval = self.fast_scan_interval
                _LOGGER.debug("Using fast scan interval: %s seconds", current_interval)
        
        # Update coordinator interval if needed
        if self.update_interval != timedelta(seconds=current_interval):
            self.update_interval = timedelta(seconds=current_interval)
            _LOGGER.debug("Updated scan interval to %s seconds", current_interval)
        
        # Fetch data
        try:
            return await self.client.get_stop_data(self.stop_customer_code)
        except Exception as error:
            _LOGGER.error("Error fetching stop data: %s", error)
            raise
