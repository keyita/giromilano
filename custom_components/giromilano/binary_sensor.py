"""Diagnostics for a GiroMilano stop.

Whether polling is running is not something a user can see anywhere else: the
stop's data entities go unavailable for two very different reasons — polling is
paused on purpose, or the API is failing — and the refresh interval reports what
the cadence would be, not what is armed. This sensor answers that one question,
and it stays readable in both cases, because a pause is exactly when a user
needs to be told that the pause is the reason.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import GiromilanoConfigEntry, GiromilanoUpdateCoordinator, stop_device_info
from .const import (
    ATTR_IN_POLL_WINDOW,
    ATTR_POLLING_ENABLED,
    ATTR_POLL_WINDOW_START,
    ATTR_POLL_WINDOW_UNTIL,
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: GiromilanoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the stop's polling diagnostic."""
    async_add_entities([GiromilanoPollingActiveSensor(entry.runtime_data.coordinator, entry)])


class GiromilanoPollingActiveSensor(
    CoordinatorEntity[GiromilanoUpdateCoordinator], BinarySensorEntity
):
    """Whether the stop is being polled right now.

    Diagnostic rather than primary: it reports on the integration's own
    behaviour, not on the stop. It keeps Home Assistant's stock more-info
    dialog instead of the stop's rich view, which belongs to the entities
    showing departures.
    """

    _attr_has_entity_name = True
    _attr_name = "Polling active"
    _attr_device_class = BinarySensorDeviceClass.RUNNING
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
    ) -> None:
        """Initialize the diagnostic."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_polling_active"
        self._attr_device_info = stop_device_info(entry)

    @property
    def available(self) -> bool:
        """Always report: this is the entity that explains an unavailable stop."""
        return True

    @property
    def is_on(self) -> bool:
        """Whether a refresh is actually scheduled."""
        return self.coordinator.polling_active

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Open up the conditions behind a ``false``.

        The state is one bit over three conditions — the user's switch, the
        daily window, and Home Assistant's own per-entry "disable polling" —
        and the state alone cannot say which one is holding polling back. That
        answer is the first thing anyone asks when their stop stops updating,
        so the switch and the window are spelled out here.
        """
        coordinator = self.coordinator
        return {
            ATTR_POLLING_ENABLED: coordinator.polling_enabled,
            ATTR_IN_POLL_WINDOW: coordinator.in_poll_window,
            ATTR_POLL_WINDOW_START: coordinator.poll_window_start,
            ATTR_POLL_WINDOW_UNTIL: coordinator.poll_window_until,
        }
