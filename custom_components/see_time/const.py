"""Constants for the See-Time integration."""

from enum import StrEnum

from homeassistant.helpers import config_validation as cv

DOMAIN = "see_time"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CONF_LOG_LEVEL = "log_level"

# Optional control credentials. Without both, the integration stays read-only (no switch entity).
CONF_PASSWORD = "password"
CONF_USER_ID = "user_id"

# What the plug itself draws, in watts. The plug does not report it, so it is an option.
CONF_DEVICE_POWER_OFF = "device_power_off"
CONF_DEVICE_POWER_ON = "device_power_on"
DEFAULT_DEVICE_POWER_OFF = 0.5
DEFAULT_DEVICE_POWER_ON = 0.9
MAX_DEVICE_POWER = 10.0


class LogLevelEnum(StrEnum):
    """Log levels for the See-Time integration."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


DEFAULT_LOG_LEVEL = LogLevelEnum.WARNING

DEFAULT_PORT = 20003
# The plug sends a frame about every 1.5 seconds
CONFIG_FLOW_TIMEOUT = 10.0
# How long the config flow listens for plugs broadcasting on the network before showing the list
DISCOVERY_TIMEOUT = 6.0
FRAME_TIMEOUT = 30.0
