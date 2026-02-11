"""Sensor platform for GiroMilano ATM integration."""
from __future__ import annotations

import logging
from typing import Any, Dict

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    ATTR_DIRECTION,
    ATTR_JOURNEY_PATTERN_ID,
    ATTR_LINE_CODE,
    ATTR_LINE_DESCRIPTION,
    ATTR_TRAFFIC_BULLETINS,
    ATTR_WAIT_MESSAGE,
    CONF_LINE_WHITELIST,
    CONF_STOP_CUSTOMER_CODE,
    CONF_STOP_DESCRIPTION,
    DOMAIN,
    ATTRIBUTION,
)
from . import GiromilanoUpdateCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up GiroMilano ATM sensors based on a config entry."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    
    # Wait for first update
    await coordinator.async_config_entry_first_refresh()
    
    # Get stop data
    stop_data = coordinator.data
    
    # Check if we have line data
    if not stop_data or "lines" not in stop_data:
        _LOGGER.error("No line data found for stop %s", entry.data[CONF_STOP_DESCRIPTION])
        return
    
    # Filter lines based on whitelist if provided
    entities = []
    line_whitelist = entry.data.get(CONF_LINE_WHITELIST, [])
    
    for line in stop_data["lines"]:
        line_code = line.get("line_code")
        
        # Skip if whitelist is provided and this line is not in it
        if line_whitelist and line_code not in line_whitelist:
            continue
        
        entities.append(
            GiromilanoLineSensor(
                coordinator=coordinator,
                entry=entry,
                line_code=line_code,
                line_data=line,
            )
        )
    
    async_add_entities(entities)


class GiromilanoLineSensor(CoordinatorEntity, SensorEntity):
    """Representation of a GiroMilano ATM line sensor."""

    def __init__(
        self, 
        coordinator: GiromilanoUpdateCoordinator,
        entry: ConfigEntry,
        line_code: str,
        line_data: dict,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        
        self.entry = entry
        self.line_code = line_code
        self._line_data = line_data
        
        stop_description = entry.data[CONF_STOP_DESCRIPTION]
        stop_code = entry.data[CONF_STOP_CUSTOMER_CODE]
        
        # Use stop code in the name if available
        self._attr_name = f"ATM {stop_description} {line_code}"
            
        # Use stop code in unique_id to avoid collisions
        self._attr_unique_id = f"{entry.entry_id}"
            
        self._attr_name = f"ATM {stop_description} ({stop_code}) - {line_code}"
        self._attr_unique_id = f"{entry.entry_id}_{stop_code}_{line_code}"
        self._attr_attribution = ATTRIBUTION
        
        # Set device info
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"ATM {stop_description} [{stop_code}]",
            manufacturer="ATM Milano",
            model="GiroMilano",
        )

    @property
    def native_value(self) -> str:
        """Return the state of the sensor with better error handling."""
        try:
            # Update line data from coordinator
            if self.coordinator.data and "lines" in self.coordinator.data:
                for line in self.coordinator.data["lines"]:
                    if line.get("line_code") == self.line_code:
                        self._line_data = line
                        break
            
            return self._line_data.get("wait_message", "Unavailable")
        except Exception as err:
            _LOGGER.error("Error getting state for %s: %s", self.entity_id, err)
            return "Error"

    @property
    def extra_state_attributes(self) -> Dict[str, Any]:
        """Return the state attributes."""
        return {
            ATTR_LINE_CODE: self._line_data.get("line_code"),
            ATTR_LINE_DESCRIPTION: self._line_data.get("line_description"),
            ATTR_DIRECTION: self._line_data.get("direction"),
            ATTR_WAIT_MESSAGE: self._line_data.get("wait_message"),
            ATTR_TRAFFIC_BULLETINS: self._line_data.get("traffic_bulletins", []),
            ATTR_JOURNEY_PATTERN_ID: self._line_data.get("journey_pattern_id"),
        }
