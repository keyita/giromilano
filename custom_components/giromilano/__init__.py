"""The GiroMilano ATM integration."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .client import CannotConnect, GiromilanoClient
from .const import (
    CONF_COOKIE,
    CONF_CREATE_ZONE,
    CONF_FAST_MODE_ENTITY,
    CONF_FAST_SCAN_INTERVAL,
    CONF_SCAN_INTERVAL,
    CONF_STOP_CUSTOMER_CODE,
    DEFAULT_FAST_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LOGGER,
)

PLATFORMS: list[Platform] = [Platform.SENSOR]

type GiromilanoConfigEntry = ConfigEntry["GiromilanoRuntimeData"]


@dataclass
class GiromilanoRuntimeData:
    """Runtime data for a GiroMilano config entry."""

    client: GiromilanoClient
    coordinator: GiromilanoUpdateCoordinator


def entry_settings(entry: GiromilanoConfigEntry) -> dict[str, Any]:
    """Return entry options overlaid on entry data (options win)."""
    return {**entry.data, **entry.options}


async def async_setup_entry(hass: HomeAssistant, entry: GiromilanoConfigEntry) -> bool:
    """Set up GiroMilano from a config entry."""
    client = GiromilanoClient(entry_settings(entry).get(CONF_COOKIE))
    coordinator = GiromilanoUpdateCoordinator(hass, entry, client)
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        # Do not leak the HTTP/2 pool when setup fails and is retried.
        await client.async_close()
        raise
    entry.async_on_unload(client.async_close)
    entry.runtime_data = GiromilanoRuntimeData(client=client, coordinator=coordinator)
    entry.async_on_unload(entry.add_update_listener(options_updated))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if entry.data.get(CONF_CREATE_ZONE, False):
        from . import zone

        await zone.async_setup_entry(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GiromilanoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def options_updated(hass: HomeAssistant, entry: GiromilanoConfigEntry) -> None:
    """Reload the entry so option changes (whitelist, cadences, gate) apply."""
    await hass.config_entries.async_reload(entry.entry_id)


class GiromilanoUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator fetching all lines of one stop in a single API call."""

    config_entry: GiromilanoConfigEntry

    def __init__(
        self,
        hass: HomeAssistant,
        entry: GiromilanoConfigEntry,
        client: GiromilanoClient,
    ) -> None:
        """Initialize the coordinator."""
        settings = entry_settings(entry)
        self.client = client
        self.stop_customer_code = entry.data[CONF_STOP_CUSTOMER_CODE]
        self.scan_interval = settings.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
        self.fast_scan_interval = settings.get(
            CONF_FAST_SCAN_INTERVAL, DEFAULT_FAST_SCAN_INTERVAL
        )
        self.fast_mode_entity = settings.get(CONF_FAST_MODE_ENTITY)

        super().__init__(
            hass,
            LOGGER,
            name=f"{DOMAIN}_{self.stop_customer_code}",
            config_entry=entry,
            update_interval=timedelta(seconds=self.scan_interval),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch stop data; adapt cadence to the fast-mode gate."""
        if (
            self.fast_mode_entity
            and (gate := self.hass.states.get(self.fast_mode_entity))
            and gate.state == "on"
        ):
            self.update_interval = timedelta(seconds=self.fast_scan_interval)
        else:
            self.update_interval = timedelta(seconds=self.scan_interval)

        try:
            return await self.client.get_stop_data(self.stop_customer_code)
        except CannotConnect as err:
            raise UpdateFailed(f"Cannot connect to ATM: {err}") from err
