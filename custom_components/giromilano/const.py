"""Constants for the GiroMilano ATM integration."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "giromilano"
ATTRIBUTION = "Data provided by ATM Milano (https://giromilano.atm.it/)"

CONF_COOKIE = "cookie"
CONF_STOP_CUSTOMER_CODE = "customer_code"
CONF_STOP_DESCRIPTION = "description"
CONF_STOP_ADDRESS = "address"
CONF_STOP_LINES = "lines"
CONF_LINE_WHITELIST = "line_whitelist"
CONF_CREATE_ZONE = "create_zone"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_FAST_SCAN_INTERVAL = "fast_scan_interval"
CONF_FAST_MODE_ENTITY = "fast_mode_entity"
CONF_STOP_CODE = "code"

# Defaults
DEFAULT_SCAN_INTERVAL = 300  # seconds; ATM pushes predictions on checkpoints
DEFAULT_FAST_SCAN_INTERVAL = 30  # seconds; floor worth polling at
DEFAULT_ZONE_RADIUS = 100  # meters; informational presence anchor

# Client
REQUEST_TIMEOUT = 10  # seconds

# Attributes
ATTR_LINE_CODE = "line_code"
ATTR_LINE_DESCRIPTION = "line_description"
ATTR_DIRECTION = "direction"
ATTR_WAIT_MESSAGE = "wait_message"
ATTR_TRAFFIC_BULLETINS = "traffic_bulletins"
ATTR_JOURNEY_PATTERN_ID = "journey_pattern_id"
ATTR_MINUTES = "minutes"
ATTR_TIMETABLE_URL = "timetable_url"
ATTR_LINE_CODES = "line_codes"

# Attributes of the stop snapshot entity. Everything from ATTR_SUMMARY down is
# excluded from the recorder (see GiromilanoStopSensor) because it is large and
# rewritten on every poll.
ATTR_STOP_CODE = "stop_code"
ATTR_STOP_CUSTOMER_CODE = "stop_customer_code"
ATTR_STOP_DESCRIPTION = "stop_description"
ATTR_STOP_ADDRESS = "stop_address"
ATTR_MUNICIPALITY = "municipality"
ATTR_LATITUDE = "latitude"
ATTR_LONGITUDE = "longitude"
ATTR_LINE_COUNT = "line_count"
ATTR_NEXT_DEPARTURE = "next_departure"
ATTR_SUMMARY = "summary"
ATTR_LINES = "lines"
ATTR_LINES_DATA = "lines_data"
ATTR_MISSING_LINES = "missing_lines"
ATTR_TIMETABLE_URLS = "timetable_urls"

# Attributes describing the polling cadence and freshness.
ATTR_REFRESH_INTERVAL = "refresh_interval"
ATTR_SCAN_INTERVAL = "scan_interval"
ATTR_FAST_SCAN_INTERVAL = "fast_scan_interval"
ATTR_FAST_MODE = "fast_mode"
ATTR_LAST_UPDATE = "last_update"
ATTR_LAST_UPDATE_SUCCESS = "last_update_success"

# Undocumented frontend hook: the value names the custom element the more-info
# dialog renders as its default view. Home Assistant filters this attribute out
# of the dialog's own attribute table.
MORE_INFO_ATTRIBUTE = "custom_ui_more_info"
MORE_INFO_ELEMENT = "giromilano-more-info"

# Frontend card: served by the integration and auto-loaded on every page.
CARD_FILENAME = "giromilano-card.js"
CARD_URL_PATH = f"/{DOMAIN}/{CARD_FILENAME}"
