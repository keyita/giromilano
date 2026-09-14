"""Sensor platform for GiroMilano ATM."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import GiromilanoConfigEntry, GiromilanoUpdateCoordinator
from .const import (
    ATTR_DIRECTION,
    ATTR_JOURNEY_PATTERN_ID,
    ATTR_LINE_CODE,
    ATTR_LINE_DESCRIPTION,
    ATTR_TRAFFIC_BULLETINS,
    ATTR_WAIT_MESSAGE,
    ATTRIBUTION,
    CONF_LINE_WHITELIST,
    CONF_STOP_CODE,
    CONF_STOP_DESCRIPTION,
    DOMAIN,
)

_WAIT_MINUTES = re.compile(r"(\d+)\s*min", re.IGNORECASE)


def parse_wait_minutes(wait_message: str | None) -> int | None:
    """Extract numeric minutes from a WaitMessage like '8 min'; None if not numeric."""
    if not wait_message:
        return None
    if match := _WAIT_MINUTES.search(wait_message):
        return int(match.group(1))
    return None


def line_sensor_key(line: dict[str, Any]) -> str:
    """Stable per-departure key: journey pattern id, else line+direction."""
    if journey_pattern_id := line.get("journey_pattern_id"):
        return str(journey_pattern_id)
    return f"{line.get('line_code')}_{line.get('direction')}"


async def async_setup_entry(
    hass,
    entry: GiromilanoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up one sensor per (line, direction) predicted at the stop."""
    coordinator = entry.runtime_data.coordinator

    settings = {**entry.data, **entry.options}
    whitelist = settings.get(CONF_LINE_WHITELIST, [])
    known_keys: set[str] = set()

    for line in (coordinator.data or {}).get("lines", []):
        key = line_sensor_key(line)
        if key in known_keys:
            continue
        known_keys.add(key)
        if whitelist and line.get("line_code") not in whitelist:
            continue
        async_add_entities([GiromilanoDepartureSensor(coordinator, entry, line)])


class GiromilanoDepartureSensor(CoordinatorEntity, SensorEntity):
    """Minutes-to-departure for one (line, direction) at the stop."""

    _attr_attribution = ATTRIBUTION
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = "min"
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
        line: dict[str, Any],
    ) -> None:
        """Initialize the sensor from the line snapshot at setup time."""
        super().__init__(coordinator)
        self.entry = entry
        self.sensor_key = line_sensor_key(line)
        self.line_code = line.get("line_code")

        stop_description = entry.data[CONF_STOP_DESCRIPTION]
        stop_code = entry.data.get(CONF_STOP_CODE, entry.data.get("customer_code"))

        self._attr_unique_id = f"{entry.entry_id}_{self.sensor_key}"
        self._attr_name = f"{stop_description} {line.get('line_code')}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"{stop_description} [{stop_code}]",
            manufacturer="ATM Milano",
            model="GiroMilano",
        )

    @property
    def _current_line(self) -> dict[str, Any] | None:
        """The freshest line payload matching this sensor's key."""
        for line in (self.coordinator.data or {}).get("lines", []):
            if line_sensor_key(line) == self.sensor_key:
                return line
        return None

    @property
    def native_value(self) -> int | None:
        """Numeric minutes to departure; unknown when the message is prose."""
        if (line := self._current_line) is None:
            return None
        return parse_wait_minutes(line.get("wait_message"))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Raw WaitMessage prose and line metadata ride as attributes."""
        line = self._current_line or {}
        return {
            ATTR_LINE_CODE: line.get("line_code"),
            ATTR_LINE_DESCRIPTION: line.get("line_description"),
            ATTR_DIRECTION: line.get("direction"),
            ATTR_WAIT_MESSAGE: line.get("wait_message"),
            ATTR_TRAFFIC_BULLETINS: line.get("traffic_bulletins", []),
            ATTR_JOURNEY_PATTERN_ID: line.get("journey_pattern_id"),
        }
