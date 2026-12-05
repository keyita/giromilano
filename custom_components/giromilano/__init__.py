"""The GiroMilano ATM integration."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.event import async_track_point_in_time, async_track_time_change
from homeassistant.helpers.update_coordinator import (
    TimestampDataUpdateCoordinator,
    UpdateFailed,
)
from homeassistant.util import dt as dt_util

from .client import CannotConnect, GiromilanoClient
from .const import (
    CONF_COOKIE,
    CONF_CREATE_ZONE,
    CONF_FAST_SCAN_INTERVAL,
    CONF_POLL_START,
    CONF_POLL_UNTIL,
    CONF_SCAN_INTERVAL,
    CONF_STALE_AFTER,
    CONF_STOP_CUSTOMER_CODE,
    CONF_STOP_DESCRIPTION,
    DEFAULT_FAST_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STALE_AFTER,
    DOMAIN,
    LOGGER,
    MIN_STALE_AFTER,
)
from .frontend import async_register_card

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.BINARY_SENSOR,
]

type GiromilanoConfigEntry = ConfigEntry["GiromilanoRuntimeData"]


@dataclass
class GiromilanoRuntimeData:
    """Runtime data for a GiroMilano config entry."""

    client: GiromilanoClient
    coordinator: GiromilanoUpdateCoordinator


def entry_settings(entry: GiromilanoConfigEntry) -> dict[str, Any]:
    """Return entry options overlaid on entry data (options win)."""
    return {**entry.data, **entry.options}


def stop_device_info(entry: GiromilanoConfigEntry) -> DeviceInfo:
    """The one device shared by every entity of this stop.

    Named after the stop's customer code — the one printed on the stop and in the
    site's URLs. The vendor's numeric POI code names nothing a user ever sees; it
    still rides along as the stop entity's `stop_code` attribute.
    """
    stop_description = entry.data[CONF_STOP_DESCRIPTION]
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=f"{stop_description} [{entry.data[CONF_STOP_CUSTOMER_CODE]}]",
        manufacturer="ATM Milano",
        model="GiroMilano",
        configuration_url="https://giromilano.atm.it/",
    )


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
    # After the first refresh: the window edges only re-apply a cadence the
    # gates have already had their say in, and there are destinations to look
    # up only once there is data to read them from.
    coordinator.async_start_window_edges()
    await coordinator.async_load_destinations()
    await async_register_card(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    if entry.data.get(CONF_CREATE_ZONE, False):
        from . import zone

        await zone.async_setup_entry(hass, entry)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: GiromilanoConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def options_updated(hass: HomeAssistant, entry: GiromilanoConfigEntry) -> None:
    """Reload the entry so option changes (whitelist, cadences, gates) apply."""
    await hass.config_entries.async_reload(entry.entry_id)


def _parse_time_setting(value: Any) -> time | None:
    """Read one stored time option, whichever form storage kept it in.

    A ``datetime.time`` survives in memory between the options flow and the
    reload it triggers; once written to ``.storage`` it comes back as the ISO
    string the serializer put there. ``dt_util.parse_time`` reads both, and a
    value it cannot read is dropped rather than allowed to break polling.
    """
    if not value:
        return None
    try:
        return dt_util.parse_time(value)
    except (TypeError, ValueError):
        LOGGER.warning("Ignoring unreadable polling time %r", value)
        return None


def parse_poll_window(settings: dict[str, Any]) -> tuple[time, time] | None:
    """The daily window polling is allowed in; None means all day.

    Both ends are needed to mean anything: the options flow rejects a lone one,
    so this only meets a hand-edited entry, and there "poll all day" is the
    safer reading of a typo than a stop that silently never polls again.
    """
    start = _parse_time_setting(settings.get(CONF_POLL_START))
    until = _parse_time_setting(settings.get(CONF_POLL_UNTIL))
    if start is None or until is None:
        if (start is None) != (until is None):
            LOGGER.warning(
                "Polling window needs both a start and an end time; polling all day"
            )
        return None
    return (start, until)


def in_window(now: time, window: tuple[time, time] | None) -> bool:
    """Whether a local time falls inside the polling window.

    The end is exclusive, so a window closing at 00:00 does not poll at
    midnight. A window opening after it closes wraps over midnight — 22:00 to
    06:00 is the night, not the empty set — and two identical times mean all
    day, since a zero-length window would otherwise mean "never poll", which
    nobody asks for by typing a time twice.
    """
    if window is None:
        return True
    start, until = window
    if start == until:
        return True
    if start < until:
        return start <= now < until
    return now >= start or now < until


def stale_after_seconds(settings: dict[str, Any]) -> int:
    """How long a reading stays usable, floored at MIN_STALE_AFTER."""
    try:
        value = int(settings.get(CONF_STALE_AFTER, DEFAULT_STALE_AFTER))
    except (TypeError, ValueError):
        return DEFAULT_STALE_AFTER
    return max(value, MIN_STALE_AFTER)


class GiromilanoUpdateCoordinator(TimestampDataUpdateCoordinator[dict[str, Any]]):
    """Coordinator fetching all lines of one stop in a single API call.

    Timestamp-flavoured so entities can report when the stop was last reached
    successfully, which is the freshness signal both the diagnostics and the
    availability of every data entity are built on.
    """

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
        self._poll_window = parse_poll_window(settings)
        self._stale_after = stale_after_seconds(settings)
        self._fast_mode_source: Callable[[], bool] | None = None
        self._polling_source: Callable[[], bool] | None = None
        self._stale_unsub: Callable[[], None] | None = None
        self._destinations: dict[str, str] = {}

        super().__init__(
            hass,
            LOGGER,
            name=f"{DOMAIN}_{self.stop_customer_code}",
            config_entry=entry,
            update_interval=timedelta(seconds=self.scan_interval),
        )

    @callback
    def async_register_fast_mode(self, is_active: Callable[[], bool]) -> None:
        """Let the stop's fast-mode switch report the gate.

        The switch owns the state — it restores across restarts — so the
        coordinator asks it instead of caching a copy that could drift.
        """
        self._fast_mode_source = is_active

    @callback
    def async_register_polling(self, is_enabled: Callable[[], bool]) -> None:
        """Let the stop's polling switch report its gate, on the same terms."""
        self._polling_source = is_enabled

    @property
    def fast_mode_active(self) -> bool:
        """Whether the stop's switch is arming fast polling right now."""
        return bool(self._fast_mode_source and self._fast_mode_source())

    @property
    def polling_enabled(self) -> bool:
        """Whether the stop's own switch allows polling at all.

        True until the switch registers: the setup refresh always runs, it is
        what the entities are built from.
        """
        return True if self._polling_source is None else self._polling_source()

    @property
    def in_poll_window(self) -> bool:
        """Whether the local clock is inside the configured daily window."""
        return in_window(dt_util.now().time(), self._poll_window)

    @property
    def polling_active(self) -> bool:
        """Whether polling is really running, both gates and Home Assistant's.

        ``pref_disable_polling`` is the per-entry preference a user can flip in
        the entry's system options; Home Assistant then arms no tick at all, so
        reporting "polling" here while it does would make the diagnostic lie.
        """
        return (
            not self.config_entry.pref_disable_polling
            and self.polling_enabled
            and self.in_poll_window
        )

    @property
    def poll_window_start(self) -> str | None:
        """Local time the window opens, as "HH:MM"; None when polling all day."""
        return self._poll_window[0].strftime("%H:%M") if self._poll_window else None

    @property
    def poll_window_until(self) -> str | None:
        """Local time the window closes, as "HH:MM"; None when polling all day."""
        return self._poll_window[1].strftime("%H:%M") if self._poll_window else None

    @property
    def stale_after(self) -> int:
        """Seconds after which a reading stops being usable."""
        return self._stale_after

    @property
    def data_is_fresh(self) -> bool:
        """Whether the newest successful read is still inside the stale window.

        Availability follows this, not the last poll's outcome: a single failed
        poll must not blank a dashboard, and a stop held back by a gate is the
        same situation seen from the data's side. A forced read while paused
        resets it, which is what lets a user pull one reading out of a paused
        stop and actually see it.
        """
        last_success = self.last_update_success_time
        if last_success is None:
            return False
        return (dt_util.utcnow() - last_success).total_seconds() < self._stale_after

    def destination_for(self, line: dict[str, Any]) -> str | None:
        """Where a line is heading, when its journey pattern resolved one."""
        return self._destinations.get(line.get("journey_pattern_id"))

    async def async_load_destinations(self) -> None:
        """Resolve where each line at the stop goes, once per setup.

        The stop payload gives a line's direction as 0/1, which says nothing to
        a user, and its description lists both termini in a free-form string
        ("N57 - Quarto Oggiaro - Cairoli M1") that cannot be read as one. The
        journey pattern's own stop list is ordered and ends at the terminus, so
        it is asked once here — one call per pattern, in parallel, never per
        poll — and a pattern the API does not answer for simply has none.
        """
        pattern_ids = {
            pattern_id
            for line in (self.data or {}).get("lines", [])
            if (pattern_id := line.get("journey_pattern_id"))
        }
        if not pattern_ids:
            return
        resolved = await asyncio.gather(
            *(self.client.get_journey_destination(pattern_id) for pattern_id in pattern_ids)
        )
        self._destinations = {
            pattern_id: destination
            for pattern_id, destination in zip(pattern_ids, resolved, strict=True)
            if destination
        }

    @callback
    def async_apply_cadence(self) -> None:
        """Arm the interval the gates ask for, or park polling entirely.

        Called when a gate moves, at a window edge and at the start of every
        poll (a no-op in the steady state, and what picks up a gate restored at
        startup). Setting ``update_interval`` only stores the value — the tick
        already scheduled keeps its own delay — so arming and parking re-arm or
        cancel it by hand, the way core integrations drive their own cadence
        (tomorrowio, tesla_fleet). ``async_set_updated_data`` is not an option:
        it publishes a success that never happened and drops a refresh a user
        had queued.
        """
        if not self.polling_active:
            wanted: timedelta | None = None
        elif self.fast_mode_active:
            wanted = timedelta(seconds=self.fast_scan_interval)
        else:
            wanted = timedelta(seconds=self.scan_interval)

        if wanted == self.update_interval:
            return
        self.update_interval = wanted
        if wanted is None:
            self._async_unsub_refresh()
        else:
            self._schedule_refresh()
        # A gate flip is a visible event: the diagnostics have to say so before
        # any poll it may or may not ask for.
        self.async_update_listeners()

    @callback
    def async_start_window_edges(self) -> None:
        """Re-apply the cadence whenever the daily window opens or closes.

        The predicate is read live, so these only ever save waiting: a missed or
        folded edge cannot desync the window, it can only delay the wake-up.
        """
        window = self._poll_window
        if window is None or window[0] == window[1]:
            return
        for edge in window:
            self.config_entry.async_on_unload(
                async_track_time_change(
                    self.hass,
                    self._async_window_edge,
                    # Explicit second: the primitive reads None as "any second",
                    # which would fire sixty times per boundary.
                    second=edge.second,
                    minute=edge.minute,
                    hour=edge.hour,
                )
            )

    async def _async_window_edge(self, _now: datetime) -> None:
        """Arm or park at a window boundary, and read the stop when it opens."""
        self.async_apply_cadence()
        if self.polling_active:
            await self.async_request_refresh()

    @callback
    def _async_refresh_finished(self) -> None:
        """Wake the entities up when their readings stop being usable.

        Availability is only read when a state is written, so with polling
        parked nothing would ever flip to ``unavailable`` on its own. This arms
        the one write that does — from the newest successful read, whether the
        refresh that just finished succeeded or not.
        """
        super()._async_refresh_finished()
        if self._stale_unsub is not None:
            self._stale_unsub()
            self._stale_unsub = None

        last_success = self.last_update_success_time
        if last_success is None:
            return
        deadline = last_success + timedelta(seconds=self._stale_after)
        if deadline <= dt_util.utcnow():
            # The readings are already stale — a failed poll on top of an old
            # reading — so say so now instead of arming a timer in the past.
            self.async_update_listeners()
            return
        self._stale_unsub = async_track_point_in_time(
            self.hass, self._async_data_went_stale, deadline
        )

    @callback
    def _async_data_went_stale(self, _now: datetime) -> None:
        """Republish: every data entity re-reads its availability and drops out."""
        self._stale_unsub = None
        self.async_update_listeners()

    async def async_shutdown(self) -> None:
        """Stop the staleness wake-up along with the polling."""
        if self._stale_unsub is not None:
            self._stale_unsub()
            self._stale_unsub = None
        await super().async_shutdown()

    @property
    def effective_scan_interval(self) -> int | None:
        """Seconds armed for the next poll, or None while polling is parked.

        The armed value, so this is what Home Assistant will actually do; None
        is the honest answer once the gates have parked the tick, and the reason
        the diagnostic reads unknown rather than naming an interval nothing runs
        at. The fast-mode gate is reported next to it rather than folded into
        one synthesized number, because right after a restart the armed tick can
        still be the slow one the first refresh scheduled.
        """
        if interval := self.update_interval:
            return int(interval.total_seconds())
        return None

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch stop data; adapt cadence to the gates."""
        # Armed before the fetch: the coordinator schedules the next refresh
        # only after this returns, so the new interval arms the following tick.
        self.async_apply_cadence()

        try:
            return await self.client.get_stop_data(self.stop_customer_code)
        except CannotConnect as err:
            raise UpdateFailed(f"Cannot connect to ATM: {err}") from err
