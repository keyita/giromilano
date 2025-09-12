# Home Assistant Giromilano (ATM Milano)

This is an integration for the ATM Milano Stops timetable (Tram + Bus lines).
This allows you to have a schedule of the Tram + Bus lines in your home assistant.

## Prerequisites

1. Get a session Cookie by inspecting your browser while opening the following [link](https://giromilano.atm.it/proxy.tpportal/api/tpPortal/tpl/stops/search/cadorna/)
   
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
3. Enter the cookie token obtained from your browser
4. Search for a stop by entering a name or location (e.g., "Duomo", "Cadorna")
5. Select the stop from the search results
6. Configure the options:
   - **Line Whitelist**: Optionally select specific lines to monitor (leave empty for all lines)
   - **Create Zone**: Create a zone entity for this stop
   - **Scan Interval**: Regular update interval in seconds (default: 300)
   - **Fast Scan Interval**: Rapid update interval in seconds (default: 30)
   - **Entity ID to enable/disable updates**: Optional input_boolean entity to control updates
   - **Entity ID to enable/disable fast updates**: Optional input_boolean entity to control fast updates

## Usage Examples

### Basic Lovelace Card

```yaml
type: entities
title: ATM Cadorna
entities:
  - entity: sensor.atm_cadorna_19
  - entity: sensor.atm_cadorna_1
  - entity: sensor.atm_cadorna_2
```

### Glance Card with Multiple Lines

```yaml
type: glance
title: ATM Duomo Lines
entities:
  - entity: sensor.atm_duomo_1
    name: Line 1
  - entity: sensor.atm_duomo_3
    name: Line 3
  - entity: sensor.atm_duomo_14
    name: Line 14
  - entity: sensor.atm_duomo_m1
    name: Metro M1
```

### Markdown Card with Traffic Bulletins

```yaml
type: markdown
title: Traffic Bulletins for Line 19
content: >
  {% set line = states.sensor.atm_cadorna_19 %}
  {% if line.attributes.traffic_bulletins %}
    {% for bulletin in line.attributes.traffic_bulletins %}
      ### {{ bulletin.title }}
      
      {{ bulletin.body|replace("<p>", "")|replace("</p>", "")|truncate(200) }}
      
      *Published: {{ bulletin.publication_date }}*
      
      ---
    {% endfor %}
  {% else %}
    No traffic bulletins available.
  {% endif %}
```

### Controlling Fast Updates with Automations

Use our blueprint to automatically enable fast updates when approaching a stop:

1. Go to **Configuration** → **Automations & Scenes** → **Blueprints**
2. Click **Import Blueprint**
3. Paste the URL: `https://github.com/keyita/giromilano/blob/main/blueprints/automation/proximity_fast_update.yaml`
4. Configure the blueprint with your person entity, zone, and helper entity

## Fair Use Policy

Use update interval (default 5 min) and enable update interval fast (30 seconds) to avoid unnecessary load on the ATM services. Consider implementing these patterns:

- Use the proximity blueprint to only activate fast updates when approaching a stop
- Set up a schedule to disable updates during hours when you don't need them
- Use the update control entities to manage updates based on your presence or needs

## Troubleshooting

- If no data appears, check your cookie token as it may have expired
- Verify the API is accessible by visiting the URL in your browser
- Enable debug logging for the integration by adding to configuration.yaml:

```yaml
logger:
  logs:
    custom_components.giromilano: debug
```

### API Access Reliability

This integration uses browser-like request headers to improve reliability when accessing the ATM API. This helps prevent request blocking and ensures compatibility with the service.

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
