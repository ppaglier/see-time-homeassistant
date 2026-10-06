"""Constants for the See-Time Light Plug integration."""

from enum import StrEnum

from homeassistant.helpers import config_validation as cv

DOMAIN = "see_time_light_plug"
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

CONF_LOG_LEVEL = "log_level"


class LogLevelEnum(StrEnum):
    """Log levels for the See-Time Light Plug integration."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


DEFAULT_LOG_LEVEL = LogLevelEnum.WARNING
