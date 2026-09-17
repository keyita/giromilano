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
4. Select the stop from the search results
5. Configure the options:
   - **Line Whitelist**: Optionally select specific lines to monitor (leave empty for all lines). This only controls which lines get a sensor of their own — the stop entity always reports every line at the stop.
   - **Create Zone**: Create a zone entity for this stop
   - **Scan Interval**: Regular update interval in seconds (default: 300)
   - **Fast Scan Interval**: Rapid update interval in seconds (default: 30)
   - **Fast-mode input_boolean entity**: Optional `input_boolean` that switches polling to the fast interval while it is `on`
   - **Cookie**: Leave empty for anonymous access; only needed if the API blocks anonymous requests

### Entities

Each stop becomes one device carrying these entities:

| Entity | What it is |
| --- | --- |
| `sensor.<stop>` | **The stop itself.** Its state is the stop name, and its attributes hold every line at the stop (not just the whitelisted ones), the traffic bulletins, the timetable PDF links and the polling cadence. Click it for the full view. |
| `sensor.<stop>_<line>` | One per whitelisted line and direction: minutes to the next departure. |
| `sensor.<stop>_last_update` | Diagnostic: when the stop was last fetched successfully. |
| `sensor.<stop>_refresh_interval` | Diagnostic: the polling interval currently armed, in seconds. |
| `zone.<stop>` | Created only if **Create Zone** is enabled. |

Entity ids are derived from the device name, which carries the stop's **customer
code** — the one the site shows and uses in its own URLs. A stop registered as
`P.za Firenze [10989]` produces `sensor.p_za_firenze_10989` for the stop and
`sensor.p_za_firenze_10989_p_za_firenze_19` for line 19. The vendor's numeric POI
code (`5779449` for that same stop) names nothing a user ever sees, so it is not
used for ids; it stays available as the stop entity's `stop_code` attribute.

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
| `unavailable` on a line sensor | The line is missing from the latest response, **or** polling is failing. Check `missing_lines` on the stop entity and the age of `sensor.<stop>_last_update` to tell those apart. |
| `unavailable` on the stop entity | The last poll failed. Both diagnostic entities stay available on purpose, so the freshness of the last good data is always visible. |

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
  - sensor.p_za_firenze_10989_p_za_firenze_19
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
  - entity: sensor.p_za_firenze_10989_p_za_firenze_19
  - entity: sensor.p_za_firenze_10989_p_za_firenze_48
```

### Glance Card with Multiple Lines

```yaml
type: glance
title: ATM P.za Firenze Lines
entities:
  - entity: sensor.p_za_firenze_10989_p_za_firenze_19
    name: Line 19
  - entity: sensor.p_za_firenze_10989_p_za_firenze_57
    name: Line 57
  - entity: sensor.p_za_firenze_10989_p_za_firenze_q78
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

Use our blueprint to automatically enable fast updates when approaching a stop:

1. Go to **Configuration** → **Automations & Scenes** → **Blueprints**
2. Click **Import Blueprint**
3. Paste the URL: `https://github.com/keyita/giromilano/blob/main/blueprints/automation/giromilano/proximity_fast_update.yaml`
4. Configure the blueprint with your person entity, zone, and helper entity

## Fair Use Policy

Use the regular update interval (default 5 min) and only switch to the fast
interval (30 seconds) when it is actually needed, to avoid unnecessary load on
the ATM services. Consider implementing these patterns:

- Use the proximity blueprint to activate fast updates only while approaching a stop
- Point the fast-mode helper at a schedule so fast updates are off at night
- Keep the fast-mode helper off while you are away: a poll costs an API call whether or not anyone reads it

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
