class SeeTimeException(Exception):
    """Base exception of the integration."""


class SeeTimeValidationException(SeeTimeException):
    """A broadcast frame could not be parsed or validated."""


class SeeTimeConnectionException(SeeTimeException):
    """Reaching or talking to the plug failed. A transient error, worth retrying."""


class SeeTimeAuthenticationException(SeeTimeException):
    """The plug rejected the credentials (wrong password or user id)."""


class SeeTimeControlException(SeeTimeException):
    """The plug refused a control command."""
