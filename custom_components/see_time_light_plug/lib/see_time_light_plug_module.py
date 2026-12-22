from logging import Logger

from custom_components.see_time_light_plug.lib.application.plug_management.handlers.set_plug_state_handler import (
    SetPlugStateHandler,
)
from custom_components.see_time_light_plug.lib.application.plug_management.handlers.verify_credentials_handler import (
    VerifyCredentialsHandler,
)
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_controller import PlugController
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_state_listener import PlugStateListener


class SeeTimeLightPlugModule:
    """Composition root of the library: holds the ports and creates the handlers.

    The Home Assistant layer inherits this module, builds the real adapters, and calls setup_handlers().
    """

    def __init__(
        self,
        *,
        logger: Logger,
        plug_state_listener: PlugStateListener,
        plug_controller: PlugController | None = None,
    ) -> None:
        self.logger = logger
        self.plug_state_listener = plug_state_listener
        self._plug_controller = plug_controller

        # Handlers, created by setup_handlers()
        self.set_plug_state_handler: SetPlugStateHandler | None = None
        self.verify_credentials_handler: VerifyCredentialsHandler | None = None

    def setup_handlers(self) -> None:
        """Create the handlers. The control handlers need a plug controller (set when credentials exist)."""

        if self._plug_controller is None:
            return

        self.set_plug_state_handler = SetPlugStateHandler(
            logger=self.logger,
            plug_controller=self._plug_controller,
        )
        self.verify_credentials_handler = VerifyCredentialsHandler(
            logger=self.logger,
            plug_controller=self._plug_controller,
        )
