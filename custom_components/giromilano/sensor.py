"""Sensor platform for GiroMilano ATM.

One device per stop, carrying:

* a stop snapshot entity holding everything the API returns about the stop —
  every line, not just the whitelisted ones, which is what the rich click-through
  view renders;
* two diagnostic entities for freshness and cadence;
* one departure sensor per whitelisted (line, direction).

All of them share the undocumented ``custom_ui_more_info`` attribute, so
clicking any of them opens the stop view instead of the plain attribute table.
"""

from __future__ import annotations

import re
from datetime import datetime
from html import unescape
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import GiromilanoConfigEntry, GiromilanoUpdateCoordinator, stop_device_info
from .const import (
    ATTR_DESTINATION,
    ATTR_DIRECTION,
    ATTR_FAST_MODE,
    ATTR_FAST_SCAN_INTERVAL,
    ATTR_JOURNEY_PATTERN_ID,
    ATTR_LAST_UPDATE,
    ATTR_LAST_UPDATE_SUCCESS,
    ATTR_LATITUDE,
    ATTR_LINE_CODE,
    ATTR_LINE_CODES,
    ATTR_LINE_COUNT,
    ATTR_LINE_DESCRIPTION,
    ATTR_LINES,
    ATTR_LINES_DATA,
    ATTR_LONGITUDE,
    ATTR_MINUTES,
    ATTR_MISSING_LINES,
    ATTR_MUNICIPALITY,
    ATTR_NEXT_DEPARTURE,
    ATTR_POLLING_ACTIVE,
    ATTR_POLL_WINDOW_START,
    ATTR_POLL_WINDOW_UNTIL,
    ATTR_REFRESH_INTERVAL,
    ATTR_SCAN_INTERVAL,
    ATTR_STALE_AFTER,
    ATTR_STOP_ADDRESS,
    ATTR_STOP_CODE,
    ATTR_STOP_CUSTOMER_CODE,
    ATTR_STOP_DESCRIPTION,
    ATTR_SUMMARY,
    ATTR_TIMETABLE_URL,
    ATTR_TIMETABLE_URLS,
    ATTR_TRAFFIC_BULLETINS,
    ATTR_WAIT_MESSAGE,
    ATTRIBUTION,
    CONF_LINE_WHITELIST,
    CONF_STOP_LINES,
    DOMAIN,
    MORE_INFO_ATTRIBUTE,
    MORE_INFO_ELEMENT,
)

_WAIT_MINUTES = re.compile(r"(\d+)\s*min", re.IGNORECASE)
_HTML_TAG = re.compile(r"<[^>]+>")
_WHITESPACE = re.compile(r"\s+")

# The vendor answers in words instead of minutes once it has nothing to count
# down. Only the answers that carry a usable meaning are mapped here; any other
# one means "no prediction", which is not the same thing as "arriving".
PROSE_WAIT_MINUTES: dict[str, int] = {
    "in arrivo": 0,  # at the stop: under two minutes, with no exact count
}

# Bulletin bodies arrive as 1-4 KB of HTML; the API repeats the same bulletin on
# every line it affects, so one poll can carry tens of KB of markup.
BULLETIN_BODY_LIMIT = 300
BULLETIN_TITLE_LIMIT = 120

NO_DATA = "—"


def _normalize_wait(wait_message: str) -> str:
    """Case- and whitespace-insensitive form of a vendor wait message."""
    return _WHITESPACE.sub(" ", wait_message).strip().casefold()


def parse_wait_minutes(wait_message: str | None) -> int | None:
    """Minutes to the next departure; None when the vendor has no prediction.

    "in arrivo" is the vendor saying the vehicle is at the stop — under two
    minutes, with no exact count — so it maps to 0 and stays a numeric state.
    That is what makes it trackable in history and what lets a "below 2 minutes"
    automation fire. It must not be folded into None along with "ricalcolo":
    that one means the opposite, the vehicle just passed and the forecast is
    being recomputed, so there genuinely is nothing to count down.
    """
    if not wait_message:
        return None
    if match := _WAIT_MINUTES.search(wait_message):
        return int(match.group(1))
    return PROSE_WAIT_MINUTES.get(_normalize_wait(wait_message))


def line_sensor_key(line: dict[str, Any]) -> str:
    """Stable per-departure key: journey pattern id, else line+direction."""
    if journey_pattern_id := line.get("journey_pattern_id"):
        return str(journey_pattern_id)
    return f"{line.get('line_code')}_{line.get('direction')}"


def html_to_text(value: str | None, limit: int = BULLETIN_BODY_LIMIT) -> str:
    """Flatten an HTML fragment to plain text and truncate it.

    Tags become a space rather than nothing, so "via<b>Varesina</b>" does not
    collapse into "viaVaresina"; an <img> therefore contributes nothing visible.
    """
    text = _WHITESPACE.sub(" ", unescape(_HTML_TAG.sub(" ", value or ""))).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def wait_display(minutes: int | None, wait_message: str | None) -> str:
    """Human display for one line: the vendor's own words whenever it used any.

    An "in arrivo" line carries minutes = 0 so that its state stays numeric, but
    the words say more than "0 min" does, so here they win over the number.
    """
    if minutes is not None and wait_message and _WAIT_MINUTES.search(wait_message):
        return f"{minutes} min"
    return html_to_text(wait_message, 40) or NO_DATA


def line_sort_key(line: dict[str, Any]) -> tuple[int, int, str]:
    """Numeric lines in numeric order first, then alphanumerics like Q78."""
    code = str(line.get("line_code") or "")
    return (0, int(code), "") if code.isdigit() else (1, 0, code)


def stop_summary(lines: list[dict[str, Any]]) -> str:
    """All lines on one readable line: '19: 5 min · 57: in arrivo · Q78: —'."""
    return " · ".join(
        f"{line.get('line_code')}: "
        f"{wait_display(parse_wait_minutes(line.get('wait_message')), line.get('wait_message'))}"
        for line in sorted(lines, key=line_sort_key)
    )


def consolidate_bulletins(lines: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate per-line bulletins into one stripped, truncated list.

    The same bulletin is attached to every line it affects, so the raw payload
    repeats each body once per line. Deduplicating and stripping is what keeps
    the stop entity's state attributes small enough to be pushed on every poll.
    """
    seen: dict[tuple[Any, Any, Any], dict[str, Any]] = {}
    for line in lines:
        for bulletin in line.get("traffic_bulletins") or []:
            key = (
                bulletin.get("title"),
                bulletin.get("publication_date"),
                bulletin.get("body"),
            )
            if (consolidated := seen.get(key)) is None:
                consolidated = seen[key] = {
                    "title": html_to_text(bulletin.get("title"), BULLETIN_TITLE_LIMIT),
                    "body": html_to_text(bulletin.get("body")),
                    "publication_date": bulletin.get("publication_date"),
                    "expiration_date": bulletin.get("expiration_date"),
                    ATTR_LINE_CODES: [],
                }
            code = line.get("line_code")
            if code and code not in consolidated[ATTR_LINE_CODES]:
                consolidated[ATTR_LINE_CODES].append(code)
    return list(seen.values())


def line_data(line: dict[str, Any], destination: str | None) -> dict[str, Any]:
    """Machine-shaped view of one line, for templates and the card.

    The destination is passed in rather than read from the line: it is resolved
    once per setup, from the journey pattern, and lives on the coordinator.
    """
    return {
        ATTR_LINE_CODE: line.get("line_code"),
        ATTR_LINE_DESCRIPTION: line.get("line_description"),
        ATTR_DIRECTION: line.get("direction"),
        ATTR_DESTINATION: destination,
        ATTR_WAIT_MESSAGE: line.get("wait_message"),
        ATTR_MINUTES: parse_wait_minutes(line.get("wait_message")),
        ATTR_JOURNEY_PATTERN_ID: line.get("journey_pattern_id"),
        ATTR_TIMETABLE_URL: line.get("timetable_url"),
        "has_bulletins": bool(line.get("traffic_bulletins")),
    }


async def async_setup_entry(
    hass,
    entry: GiromilanoConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the stop entity, the diagnostics and one sensor per whitelisted line.

    The stop snapshot and the diagnostics always exist; the whitelist only
    decides which lines get a departure sensor of their own. Everything is added
    in a single call, so a payload with no lines still creates the stop entities.
    """
    coordinator = entry.runtime_data.coordinator

    settings = {**entry.data, **entry.options}
    whitelist = settings.get(CONF_LINE_WHITELIST, [])
    known_keys: set[str] = set()

    entities: list[SensorEntity] = [
        GiromilanoStopSensor(coordinator, entry),
        GiromilanoLastUpdateSensor(coordinator, entry),
        GiromilanoRefreshIntervalSensor(coordinator, entry),
    ]

    for line in (coordinator.data or {}).get("lines", []):
        key = line_sensor_key(line)
        if key in known_keys:
            continue
        known_keys.add(key)
        if whitelist and line.get("line_code") not in whitelist:
            continue
        entities.append(GiromilanoDepartureSensor(coordinator, entry, line))

    async_add_entities(entities)


class GiromilanoEntity(CoordinatorEntity[GiromilanoUpdateCoordinator], SensorEntity):
    """Shared identity: one device per stop, and the rich click-through hook."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
    ) -> None:
        """Initialize the entity against its entry and stop device."""
        super().__init__(coordinator)
        self.entry = entry
        self._attr_device_info = stop_device_info(entry)

    @property
    def available(self) -> bool:
        """Whether the newest reading is still usable.

        Deliberately not the last poll's outcome: a single failed call must not
        blank a dashboard that showed correct times a minute ago, and a stop
        held back by a gate is the same thing seen from the data's side. The
        reading ages out instead, and that is what the stale window is for.
        """
        return self.coordinator.data_is_fresh

    @property
    def giromilano_attributes(self) -> dict[str, Any]:
        """Entity-specific attributes, merged with the shared ones."""
        return {}

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Attributes plus the more-info hook.

        The hook names the custom element the more-info dialog renders as its
        default view. Home Assistant filters the attribute itself out of the
        dialog's attribute table, so it costs the user nothing to carry it.
        """
        return {MORE_INFO_ATTRIBUTE: MORE_INFO_ELEMENT, **self.giromilano_attributes}


class GiromilanoDepartureSensor(GiromilanoEntity):
    """Minutes-to-departure for one (line, direction) at the stop."""

    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.MINUTES
    _attr_state_class = SensorStateClass.MEASUREMENT
    # Kept out of the recorder only: the live state, and therefore templates and
    # the card, still carry the bulletins.
    _unrecorded_attributes = frozenset({ATTR_TRAFFIC_BULLETINS})

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
        line: dict[str, Any],
    ) -> None:
        """Initialize the sensor from the line snapshot at setup time."""
        super().__init__(coordinator, entry)
        self.sensor_key = line_sensor_key(line)
        self.line_code = line.get("line_code")

        self._attr_unique_id = f"{entry.entry_id}_{self.sensor_key}"
        # The device already carries the stop name, so repeating it here would
        # read as "P.za Firenze [10989] P.za Firenze 19" in every card and dialog.
        self._attr_name = f"Line {line.get('line_code')}"

    @property
    def _current_line(self) -> dict[str, Any] | None:
        """The freshest line payload matching this sensor's key."""
        for line in (self.coordinator.data or {}).get("lines", []):
            if line_sensor_key(line) == self.sensor_key:
                return line
        return None

    @property
    def available(self) -> bool:
        """Unavailable once the line is gone, not merely without a prediction.

        Stale data is already mirrored by the base class. A line that
        disappeared from an otherwise fresh payload is the second case, and it
        used to sit at ``unknown`` forever, indistinguishable from "no bus in
        the next few minutes". Home Assistant drops every attribute of an
        unavailable entity, so no explanation can ride along here — the stop
        entity's ``missing_lines`` is where that question is answered.
        """
        return super().available and self._current_line is not None

    @property
    def native_value(self) -> int | None:
        """Numeric minutes to departure; unknown only when there is no forecast."""
        if (line := self._current_line) is None:
            return None
        return parse_wait_minutes(line.get("wait_message"))

    @property
    def giromilano_attributes(self) -> dict[str, Any]:
        """Raw WaitMessage prose and line metadata ride as attributes.

        ``direction`` is ATM's own 0/1 code, kept because automations and the
        card use it to tell the two directions of a line apart; ``destination``
        is the terminus it stands for, which is what a human wants to read.
        """
        line = self._current_line or {}
        return {
            ATTR_LINE_CODE: line.get("line_code"),
            ATTR_LINE_DESCRIPTION: line.get("line_description"),
            ATTR_DIRECTION: line.get("direction"),
            ATTR_DESTINATION: self.coordinator.destination_for(line),
            ATTR_WAIT_MESSAGE: line.get("wait_message"),
            ATTR_TRAFFIC_BULLETINS: line.get("traffic_bulletins", []),
            ATTR_JOURNEY_PATTERN_ID: line.get("journey_pattern_id"),
        }


class GiromilanoStopSensor(GiromilanoEntity):
    """The whole stop snapshot: every line, its bulletins, cadence and links.

    Created regardless of the whitelist, and named after its device so it reads
    as the stop's main entity (`sensor.<stop>`).
    """

    _attr_name = None
    _attr_icon = "mdi:bus-stop"
    # Volatile and large: rewritten on every poll, so the recorder must not keep
    # a copy of it. The state machine still exposes all of it.
    _unrecorded_attributes = frozenset(
        {
            ATTR_SUMMARY,
            ATTR_LINES,
            ATTR_LINES_DATA,
            ATTR_TRAFFIC_BULLETINS,
            ATTR_TIMETABLE_URLS,
            ATTR_MISSING_LINES,
        }
    )

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
    ) -> None:
        """Initialize the snapshot from the setup-time payload."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_stop"

        first_payload = (coordinator.data or {}).get("lines", [])
        settings = {**entry.data, **entry.options}
        self._baseline_lines: set[str] = {
            code for line in first_payload if (code := line.get("line_code"))
        }
        self._baseline_lines.update(entry.data.get(CONF_STOP_LINES) or [])
        self._baseline_lines.update(settings.get(CONF_LINE_WHITELIST) or [])

    @property
    def native_value(self) -> str | None:
        """The stop's description: this entity is the stop's identity."""
        return (self.coordinator.data or {}).get("stop_info", {}).get("description")

    @property
    def giromilano_attributes(self) -> dict[str, Any]:
        """The full snapshot, flat scalars first for readable rendering."""
        data = self.coordinator.data or {}
        stop_info = data.get("stop_info") or {}
        lines = data.get("lines") or []
        location = stop_info.get("location") or {}
        coordinator = self.coordinator
        last_update = coordinator.last_update_success_time

        return {
            ATTR_STOP_CODE: stop_info.get("code"),
            ATTR_STOP_CUSTOMER_CODE: stop_info.get("customer_code"),
            ATTR_STOP_DESCRIPTION: stop_info.get("description"),
            ATTR_STOP_ADDRESS: stop_info.get("address"),
            ATTR_MUNICIPALITY: stop_info.get("municipality"),
            ATTR_LATITUDE: location.get("lat"),
            ATTR_LONGITUDE: location.get("lon"),
            ATTR_LINE_COUNT: len(lines),
            ATTR_NEXT_DEPARTURE: self._next_departure(lines),
            ATTR_REFRESH_INTERVAL: coordinator.effective_scan_interval,
            ATTR_SCAN_INTERVAL: coordinator.scan_interval,
            ATTR_FAST_SCAN_INTERVAL: coordinator.fast_scan_interval,
            ATTR_FAST_MODE: coordinator.fast_mode_active,
            ATTR_POLLING_ACTIVE: coordinator.polling_active,
            ATTR_POLL_WINDOW_START: coordinator.poll_window_start,
            ATTR_POLL_WINDOW_UNTIL: coordinator.poll_window_until,
            ATTR_STALE_AFTER: coordinator.stale_after,
            ATTR_LAST_UPDATE: last_update.isoformat() if last_update else None,
            ATTR_MISSING_LINES: self._missing_lines(lines),
            ATTR_SUMMARY: stop_summary(lines),
            ATTR_LINES: [
                f"{line.get('line_code')} {line.get('line_description') or ''}".strip()
                for line in sorted(lines, key=line_sort_key)
            ],
            ATTR_LINES_DATA: [
                line_data(line, coordinator.destination_for(line))
                for line in sorted(lines, key=line_sort_key)
            ],
            ATTR_TIMETABLE_URLS: [
                url for line in lines if (url := line.get("timetable_url"))
            ],
            ATTR_TRAFFIC_BULLETINS: consolidate_bulletins(lines),
        }

    def _next_departure(self, lines: list[dict[str, Any]]) -> dict[str, Any] | None:
        """The soonest departure anywhere at the stop; arriving counts as 0."""
        candidates = [
            (minutes, line)
            for line in lines
            if (minutes := parse_wait_minutes(line.get("wait_message"))) is not None
        ]
        if not candidates:
            return None
        minutes, line = min(
            candidates, key=lambda item: (item[0], str(item[1].get("line_code")))
        )
        return {
            ATTR_LINE_CODE: line.get("line_code"),
            ATTR_WAIT_MESSAGE: line.get("wait_message"),
            ATTR_MINUTES: minutes,
        }

    def _missing_lines(self, lines: list[dict[str, Any]]) -> list[str]:
        """Baselined lines absent from the latest payload.

        A single absent payload does not prove a line stopped running — night
        and service gaps do this — so treat it as a hint rather than a status.
        Debouncing across consecutive polls is deliberately out of scope.
        """
        current = {line.get("line_code") for line in lines}
        return sorted(self._baseline_lines - current)


class GiromilanoLastUpdateSensor(GiromilanoEntity):
    """When the stop was last fetched successfully.

    Deliberately always available: Home Assistant drops an unavailable entity's
    state and attributes, and a timestamp that stops ageing is exactly the
    information you want during an outage. This is the entity that keeps
    reporting while the departure sensors and the stop snapshot are away.
    """

    _attr_name = "Last update"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    # state_class is forbidden together with device_class TIMESTAMP.
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
    ) -> None:
        """Initialize the freshness diagnostic."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_last_update"

    @property
    def available(self) -> bool:
        """Always report, so staleness stays visible while polling fails."""
        return True

    @property
    def native_value(self) -> datetime | None:
        """Aware UTC timestamp; None until the first successful poll."""
        return self.coordinator.last_update_success_time

    @property
    def giromilano_attributes(self) -> dict[str, Any]:
        """Whether the last poll worked, and the cadence it ran at."""
        return {
            ATTR_LAST_UPDATE_SUCCESS: self.coordinator.last_update_success,
            ATTR_REFRESH_INTERVAL: self.coordinator.effective_scan_interval,
            ATTR_FAST_MODE: self.coordinator.fast_mode_active,
        }


class GiromilanoRefreshIntervalSensor(GiromilanoEntity):
    """The polling cadence armed for the next fetch.

    Also always available, so the cadence stays readable during an outage. The
    gates it switches between ride along as ``fast_mode`` and ``polling_active``.
    """

    _attr_name = "Refresh interval"
    _attr_device_class = SensorDeviceClass.DURATION
    _attr_native_unit_of_measurement = UnitOfTime.SECONDS
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self,
        coordinator: GiromilanoUpdateCoordinator,
        entry: GiromilanoConfigEntry,
    ) -> None:
        """Initialize the cadence diagnostic."""
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_refresh_interval"

    @property
    def available(self) -> bool:
        """Always report: the cadence is known even when polling fails."""
        return True

    @property
    def native_value(self) -> int | None:
        """Seconds until the next poll, or None while polling is parked.

        Unknown is the honest state once a gate has cancelled the tick: there is
        no interval, and naming one would be the same lie this sensor was added
        to stop telling — a cadence reported for polling that is not running.
        """
        return self.coordinator.effective_scan_interval

    @property
    def giromilano_attributes(self) -> dict[str, Any]:
        """Live gate state next to the configured pair it switches between."""
        return {
            ATTR_FAST_MODE: self.coordinator.fast_mode_active,
            ATTR_POLLING_ACTIVE: self.coordinator.polling_active,
            ATTR_SCAN_INTERVAL: self.coordinator.scan_interval,
            ATTR_FAST_SCAN_INTERVAL: self.coordinator.fast_scan_interval,
        }
