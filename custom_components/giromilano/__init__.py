"""The GiroMilano ATM integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform, CONF_LATITUDE, CONF_LONGITUDE
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.entity_registry import async_get as async_get_entity_registry
from homeassistant.components import zone
from homeassistant.components.zone import DOMAIN as ZONE_DOMAIN
import homeassistant.helpers.config_validation as cv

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

PLATFORMS = [Platform.SENSOR, Platform.ZONE]
_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up GiroMilano ATM from a config entry."""
    cookie = entry.data[CONF_COOKIE]
    
    # Initialize client
    client = GiromilanoClient(hass, cookie)
    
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
    _LOGGER.debug("First refresh for %s", entry.entry_id)
    await coordinator.async_config_entry_first_refresh()

    # Forward to platform setups (sensors and optionally zone)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Create control entities (input_boolean helpers) for this stop
    stop_id = entry.data.get(CONF_STOP_CUSTOMER_CODE, "unknown")
    stop_description = entry.data.get(CONF_STOP_DESCRIPTION, "Unknown Stop")
    
    # If configured, create zone using configuration.yaml-like approach
    if entry.data.get(CONF_CREATE_ZONE, False):
        stop_data = coordinator.data
        if stop_data and "stop_info" in stop_data:
            stop_info = stop_data["stop_info"]
            if stop_info.get("location"):
                location = stop_info["location"]
                stop_description = entry.data.get(CONF_STOP_DESCRIPTION, "Unknown Stop")
                stop_id = entry.data.get(CONF_STOP_CUSTOMER_CODE, "unknown")
                stop_code = entry.data.get("code", "")  # Get the stop code
                
                # Create unique ID for the zone using code if available
                zone_id = f"atm_{stop_code}_{stop_id}"
                friendly_name = f"ATM {stop_description} [{stop_id}]"
                
                # Manual zone configuration
                try:
                    zone_config = {
                        "name": friendly_name,
                        CONF_LATITUDE: location.get("lat"),
                        CONF_LONGITUDE: location.get("lon"),
                        "radius": 5,
                        "icon": "mdi:bus-stop",
                        "passive": False
                    }
                    
                    # Add the zone entity directly to HA configuration
                    hass.states.async_set(
                        f"zone.{zone_id}",
                        "zoning",
                        zone_config
                    )
                    
                    _LOGGER.debug("Created zone for stop %s", stop_description)
                except Exception as e:
                    _LOGGER.error("Failed to create zone (may already exist): %s", e)

    # Create enable_update input_boolean
    enable_update_object_id = f"giromilano_{stop_id}_enable_update"
    enable_update_entity_id = f"input_boolean.{enable_update_object_id}"
    try:
        await hass.services.async_call(
            "input_boolean",
            "create",
            {
                "object_id": enable_update_object_id,
                "name": f"GiroMilano {stop_description} - Enable Update",
                "initial": True,
                "icon": "mdi:refresh",
            },
            blocking=True,
        )
        _LOGGER.debug("Created enable_update entity: %s", enable_update_entity_id)
    except Exception as e:
        _LOGGER.debug("Could not create enable_update entity (may already exist): %s", e)

    # Create enable_fast_update input_boolean
    enable_fast_update_object_id = f"giromilano_{stop_id}_enable_fast_update"
    enable_fast_update_entity_id = f"input_boolean.{enable_fast_update_object_id}"
    try:
        await hass.services.async_call(
            "input_boolean",
            "create",
            {
                "object_id": enable_fast_update_object_id,
                "name": f"GiroMilano {stop_description} - Enable Fast Update",
                "initial": False,
                "icon": "mdi:fast-forward",
            },
            blocking=True,
        )
        _LOGGER.debug("Created enable_fast_update entity: %s", enable_fast_update_entity_id)
    except Exception as e:
        _LOGGER.debug("Could not create enable_fast_update entity (may already exist): %s", e)

    # Update entry data with entity IDs if not already set.
    new_data = dict(entry.data)
    changed = False

    if not new_data.get(CONF_ENABLE_UPDATE_ENTITY):
        new_data[CONF_ENABLE_UPDATE_ENTITY] = enable_update_entity_id
        changed = True

    if not new_data.get(CONF_ENABLE_FAST_UPDATE_ENTITY):
        new_data[CONF_ENABLE_FAST_UPDATE_ENTITY] = enable_fast_update_entity_id
        changed = True

    if changed:
        hass.config_entries.async_update_entry(entry, data=new_data)

    # Ensure coordinator knows about the control entities (in case they were
    # created/added to the entry above after the coordinator was instantiated).
    coordinator.enable_update_entity = new_data.get(CONF_ENABLE_UPDATE_ENTITY)
    coordinator.enable_fast_update_entity = new_data.get(CONF_ENABLE_FAST_UPDATE_ENTITY)

    return True

async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    
    if unload_ok:
        # Close client session
        client = hass.data[DOMAIN][entry.entry_id]["client"]
        await client.close()
        hass.data[DOMAIN].pop(entry.entry_id)

        # If we created a zone for this entry, remove it from the entity registry
        if entry.data.get(CONF_CREATE_ZONE, False):
            try:
                registry = async_get_entity_registry(hass)
                entity_id = registry.async_get_entity_id(ZONE_DOMAIN, DOMAIN, f"{entry.entry_id}_zone")
                if entity_id:
                    try:
                        await registry.async_remove(entity_id)
                    except Exception as e:
                        _LOGGER.debug("Failed to remove zone entity from registry: %s", e)
                    # Also remove any lingering state
                    try:
                        hass.states.async_remove(entity_id)
                    except Exception:
                        pass
            except Exception as e:
                _LOGGER.debug("Error while cleaning up zone entity: %s", e)
    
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

    def _is_entity_active(self, entity_id):
        """Check if an entity is in an active state considering various entity types."""
        if not entity_id:
            return True  # No control entity specified means always active
            
        state = self.hass.states.get(entity_id)
        if not state:
            _LOGGER.warning("Control entity %s not found", entity_id)
            return True  # If entity doesn't exist, default to active
            
        # Get the domain to determine entity type
        domain = entity_id.split('.')[0] if '.' in entity_id else None
        
        # Check based on entity type
        if domain == 'input_boolean' or domain == 'switch' or domain == 'binary_sensor':
            # Simple on/off entities
            return state.state.lower() in ('on', 'true')
        elif domain == 'device_tracker' or domain == 'person':
            # Location-based entities
            return state.state.lower() == 'home'
        elif domain == 'input_number' or domain == 'number' or domain == 'sensor':
            # Try to interpret as numeric value (threshold of 0 means active if > 0)
            try:
                return float(state.state) > 0
            except (ValueError, TypeError):
                # Not a number, check if it's one of the standard active terms
                return state.state.lower() in ('on', 'true', 'home', 'active', 'enabled')
        elif domain == 'input_select' or domain == 'select':
            # For select entities, check if value indicates active state
            active_options = ['on', 'true', 'enabled', 'active', 'home']
            return state.state.lower() in active_options
        else:
            # Default fallback for unknown entity types
            return state.state.lower() in ('on', 'true', 'home', 'active', 'enabled')

    async def _async_update_data(self):
        """Update data via API with improved entity state handling."""
        # Check if updates are enabled via control entity
        if not self._is_entity_active(self.enable_update_entity):
            _LOGGER.debug("Updates disabled by entity %s", self.enable_update_entity)
            return self.data if self.data else {}
        
        # Determine scan interval (fast or regular)
        current_interval = self.scan_interval
        if self._is_entity_active(self.enable_fast_update_entity):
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
