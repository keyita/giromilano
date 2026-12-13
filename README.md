# Home Assistant Giromilano (ATM Milano)

This is an integration for the ATM Milano Stops timetable (Tram + Bus lines).
This allows you to have a schedule of the Tram + Bus lines in your home assistant.

## Prerequisites

None. The integration talks to the ATM GiroMilano API anonymously over HTTP/2 — no account, token, or cookie is needed.

> **Note:** The API sits behind an anti-bot edge (Akamai). If anonymous requests from your Home Assistant ever get blocked, the setup wizard automatically offers a cookie fallback: open [giromilano.atm.it](https://giromilano.atm.it/) in your browser, copy the `Cookie` request header from the developer tools (F12 → Network), and paste it into the wizard. You can also set or renew it later from the integration's **Configure** dialog.
   
## Installation

### HACS
This repo is HACS compatible and can be added in to the custom repositories in HACS

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=keyita&repository=giromilano&category=Integration)

### Manual
1. Copy the custom_components/giromilano folder into your config/custom_components folder and restart home assistant
2. Add as many integrations as the stops you want to monitor.

## Configuration

1. Go to **Settings** → **Devices & Services** → **Add Integration**
2. Search for "GiroMilano ATM" and select it
3. Search for a stop by entering a name or location (e.g., "Duomo", "Cadorna") — a single keyword works best
4. Select the stop from the search results — rows read `P.za Firenze [10989] (19, 48, 57, 69, Q78)`: the stop's name, the code the site shows, and its lines. The same label titles the integration's entry under **Settings** → **Devices & Services**. The address is only shown when it says something the name does not — the API answers `P.za Firenze` for both fields on that pole
5. Configure the options:
   - **Line Whitelist**: Optionally select specific lines to monitor (leave empty for all lines). This only controls which lines get a sensor of its own — the stop entity always reports every line at the stop.
   - **Create Zone**: Create a zone entity for this stop
   - **Scan Interval**: Regular update interval in seconds (default: 300)
   - **Fast Scan Interval**: Rapid update interval in seconds (default: 30) — used while the stop's fast-mode switch is `on`
   - **Poll From** / **Poll Until**: The daily window the stop is polled in (default: all day). Leave both empty to poll around the clock; a window opening later than it closes wraps over midnight (22:00–06:00 is the night). Outside the window the stop is read only when something asks it to — opening the window polls at once, closing it costs no call.
   - **Data Stale After**: How long a reading stays usable, in seconds (default: 600). Older than this, the data entities go `unavailable`; it must be longer than the scan interval, or every reading would expire before the next poll replaces it.
   - **Cookie**: Leave empty for anonymous access; only needed if the API blocks anonymous requests

### Entities

Each stop becomes one device carrying these entities:

| Entity | What it is |
| --- | --- |
| `sensor.<stop>` | **The stop itself.** Its state is the stop name, and its attributes hold every line at the stop (not just the whitelisted ones), the traffic bulletins, the timetable PDF links and the polling cadence. Click it for the full view. |
| `sensor.<stop>_line_<line>` | One per whitelisted line and direction: minutes to the next departure. The `destination` attribute is where the vehicle is heading (line 19 northbound: *Stazione Lambrate M2*); `direction` keeps ATM's own 0/1 code for automations that need the raw value. |
| `sensor.<stop>_last_update` | Diagnostic: when the stop was last fetched successfully. Stays available through outages and pauses — it is what a forced refresh is asked through. |
| `sensor.<stop>_refresh_interval` | Diagnostic: the polling interval currently armed, in seconds; `unknown` while polling is paused, because nothing is scheduled. |
| `switch.<stop>_fast_mode` | Poll every **Fast Scan Interval** seconds while this is `on`. Ships with the stop, `off`, and remembers its state across restarts. |
| `switch.<stop>_polling` | The master gate: `off`, the stop is not polled at all. Also ships with the stop, `on`, and remembers its state. |
| `binary_sensor.<stop>_polling_active` | Diagnostic: whether polling is really running right now — the user's switch, the daily window and Home Assistant's own per-entry "disable polling", all folded into one bit. Its attributes say which of the three holds it back. |
| `zone.<stop>` | Created only if **Create Zone** is enabled. |

Entity ids are derived from the device name, which carries the stop's **customer
code** — the one the site shows and uses in its own URLs — and from the entity's
own name. A stop registered as `P.za Firenze [10989]` produces
`sensor.p_za_firenze_10989` for the stop itself and
`sensor.p_za_firenze_10989_line_19` for line 19, which is named `Line 19` for the
same reason: the device already says which stop it is, and repeating the stop
name in every line's label reads as "P.za Firenze [10989] P.za Firenze 19". The
vendor's numeric POI code (`5779449` for that same stop) names nothing a user
ever sees, so it is not used for ids; it stays available as the stop entity's
`stop_code` attribute.

Entity ids are fixed when the entities are first registered: naming a stop after
a different code later does not rename them. To adopt these ids on an install
that predates them, remove and re-add the integration, or rename the entities
under **Settings → Devices & Services → Entities**.

### Reading the states

| State | Meaning |
| --- | --- |
| `5` | 5 minutes to the next departure. |
| `0` | The vehicle is at the stop: the API answered `In arrivo`, its answer for "under two minutes, no exact count". A real countdown, so it is tracked like any other — a `below: 2` automation fires on it. |
| `unknown` | No forecast at all: the API answered `ricalcolo` (the vehicle just passed and the prediction is being recomputed) or sent nothing for the line. The raw answer is always in the `wait_message` attribute, so `In arrivo` and `ricalcolo` stay distinguishable either way. |
| `unavailable` on a line sensor | The line is missing from the latest response, **or** the stop's data is stale. Check `missing_lines` on the stop entity: the line is listed when it disappeared from an otherwise fresh payload, and absent when the whole reading aged out. |
| `unavailable` on the stop entity | The newest successful reading is older than **Data Stale After** — which covers both a pause (switch off, or outside the polling window) and an API that stopped answering. `binary_sensor.<stop>_polling_active` says which it is, and both diagnostic sensors stay available on purpose. A failed poll no longer blanks the dashboard on its own: the last good times stay up until they are too old to be believed. |

## Usage Examples

### GiroMilano Card

The integration ships its own card and loads it automatically — there is **no**
Lovelace resource to register. Pick "GiroMilano Card" in the card picker, or:

```yaml
type: custom:giromilano-card
stop: sensor.p_za_firenze_10989
```

`stop:` renders every line at the stop. The per-line form is still supported:

```yaml
type: custom:giromilano-card
entities:
  - sensor.p_za_firenze_10989_line_19
```

Clicking a row opens the stop's detail view: every line, the traffic bulletins,
the polling cadence, and a button to refresh on demand.

> **Upgrading from 1.1.0?** If you added
> `/local/community/giromilano/giromilano-card.js` as a Lovelace resource by
> hand, delete that resource. The file no longer ships under `www/`, so it would
> 404 — the integration now serves and loads the card itself, and the old
> resource is not needed.

### Basic Lovelace Card

```yaml
type: entities
title: ATM P.za Firenze
entities:
  - entity: sensor.p_za_firenze_10989_line_19
  - entity: sensor.p_za_firenze_10989_line_48
```

### Glance Card with Multiple Lines

```yaml
type: glance
title: ATM P.za Firenze Lines
entities:
  - entity: sensor.p_za_firenze_10989_line_19
    name: Line 19
  - entity: sensor.p_za_firenze_10989_line_57
    name: Line 57
  - entity: sensor.p_za_firenze_10989_line_q78
    name: Line Q78
```

These per-line examples assume the lines are in the whitelist: without a
whitelist every line at the stop gets a sensor, and with one only the listed
lines do. The stop entity covers all of them either way.

### Markdown Card with Traffic Bulletins

The stop entity already consolidates bulletins across lines and strips their
HTML, so the template needs no cleanup:

```yaml
type: markdown
title: Traffic Bulletins
content: >
  {% set stop = 'sensor.p_za_firenze_10989' %}
  {% if state_attr(stop, 'traffic_bulletins') %}
    {% for bulletin in state_attr(stop, 'traffic_bulletins') %}
      ### {{ bulletin.title }}

      {{ bulletin.body }}

      *Lines: {{ bulletin.line_codes | join(', ') }} — published {{ bulletin.publication_date }}*

      ---
    {% endfor %}
  {% else %}
    No traffic bulletins available.
  {% endif %}
```

The per-line `traffic_bulletins` attribute still exists for compatibility, but it
carries the API's raw HTML — prefer the stop entity's stripped version.

### Controlling Fast Updates with Automations

Every stop ships with its own gate — `switch.<stop>_fast_mode` — so no helper has
to be created first: turn it on and polling speeds up. Opening it also polls
immediately, so an automation that arms it as you walk to the stop sees fresh
data at once rather than after the slow interval it interrupted.

```yaml
action:
  - service: switch.turn_on
    target:
      entity_id: switch.p_za_firenze_10989_fast_mode
```

A blueprint for the common case — arm fast polling while a person is close to
the stop, release it when they leave — is included:

1. Go to **Configuration** → **Automations & Scenes** → **Blueprints**
2. Click **Import Blueprint**
3. Paste the URL: `https://github.com/keyita/giromilano/blob/main/blueprints/automation/giromilano/proximity_fast_update.yaml`
4. Configure the blueprint with your person entity, the stop's zone and the stop's fast-mode switch

## Fair Use Policy

The integration is deliberately cheap to run, and every control below ships
with the stop itself:

- **`switch.<stop>_polling`** — the master gate. Off, the stop is not polled
  at all: it costs nothing, however long it stays off. Data entities show the
  last reading until it is older than **Data Stale After**, then go
  `unavailable`; a forced refresh (the card's button, or
  `homeassistant.update_entity`) still fetches once, without resuming polling.
- **Poll From / Poll Until** — the daily window. Nobody needs a 03:00 poll:
  set 07:00–23:00 and the stop is parked overnight and reads at once when the
  window opens. This replaces any hand-rolled "fast mode off at night"
  automation — that one only ever slowed polling down, it never stopped it.
- **`switch.<stop>_fast_mode`** — the pace, not the permission. Use the
  proximity blueprint to arm the fast interval only while actually approaching
  the stop, and keep it off otherwise: a poll costs an API call whether or not
  anyone reads it.
- **`binary_sensor.<stop>_polling_active`** — the receipt: whether polling is
  really running, with attributes saying which gate holds it back if not.

Two costs are inherent and worth knowing: adding or reconfiguring a stop polls
once immediately (the entities are built from that reading — even a paused
stop, because the restored switch does not exist until the platforms come
up), and one extra call per journey pattern resolves each line's destination
once per restart, never per poll. Home Assistant's own per-entry "Enable
polling" preference (in the entry's three-dot menu) is honored too: with it
off, `polling_active` reports off, because nothing is scheduled.

## Troubleshooting

- If no data appears, the anti-bot edge may be blocking anonymous requests: set a cookie from your browser via the integration's **Configure** dialog (see the note in Prerequisites)
- Verify the API is reachable by visiting [this URL](https://giromilano.atm.it/proxy.tpportal/api/tpPortal/tpl/stops/search/cadorna/) in your browser
- If a search finds nothing, try a shorter query with a single keyword: the API's matcher is picky about multi-word queries
- Enable debug logging for the integration by adding to configuration.yaml:

```yaml
logger:
  logs:
    custom_components.giromilano: debug
```

### Common Errors

#### "Config flow could not be loaded: {"message":"Invalid handler specified"}"

If you encounter this error during setup:

1. Make sure Home Assistant has been restarted after installation
2. Try clearing your browser cache
3. If the issue persists, reinstall the integration:
   ```bash
   # Remove the integration folder
   rm -rf config/custom_components/giromilano
   
   # Reinstall from the repository
   # Then restart Home Assistant
   ```
4. Check the Home Assistant logs for more detailed error information

## Development

- **Unit tests**: Python 3.14 — create a `.venv` from `requirements.test.txt` and run
  `pytest`.
- **UAT in a real Home Assistant**: `cmd/run` boots the component via
  [ha-local](https://github.com/keyita/homeassistant-components-dev): a containerized HA
  at production's exact pinned version, the component mounted read-only, a seed that
  skips onboarding. ha-local is not installed here — clone it beside this repo, or
  point `HA_LOCAL` at it (or put it on `PATH`).
- `ha-local.manifest.json` at the repo root declares the mounts ha-local uses:
  `custom_components/giromilano` and the `blueprints/automation/giromilano` blueprint.
- Optionally, `cmd/run <seed>` replays a saved onboarding first (`ha-local seed --list`
  lists what is available); HA version resolution falls back to `ha_version:` in a
  workspace `hadev.yaml` for external users.

## Trademarks

This project is not affiliated with, endorsed by, or sponsored by Azienda
Trasporti Milanesi S.p.A. "ATM", "GiroMilano" and the ATM logo are trademarks
of Azienda Trasporti Milanesi S.p.A.; they are used here nominatively, to
identify the public service this integration reads, and the logo identifies
the integration itself in Home Assistant's device pages.
