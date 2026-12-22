from logging import Logger

from custom_components.see_time_light_plug.lib.application.plug_management.commands.verify_credentials_command import (
    VerifyCredentialsCommand,
)
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_controller import PlugController


class VerifyCredentialsHandler:
    """Action handler: check control credentials against a plug, without changing its state."""

    def __init__(self, *, logger: Logger, plug_controller: PlugController) -> None:
        self.__logger = logger
        self.__plug_controller = plug_controller

    def handle(self, command: VerifyCredentialsCommand) -> None:
        """Handle the request to verify the credentials."""
        self.__plug_controller.verify_credentials(device_id=command.device_id)
        self.__logger.debug("Credentials accepted by plug %s", command.device_id)
