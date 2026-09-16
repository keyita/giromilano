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
