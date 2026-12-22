from logging import Logger

from custom_components.see_time_light_plug.lib.application.plug_management.commands.set_plug_state_command import (
    SetPlugStateCommand,
)
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_controller import PlugController


class SetPlugStateHandler:
    """Action handler: switch the plug on or off through the PlugController port."""

    def __init__(self, *, logger: Logger, plug_controller: PlugController) -> None:
        self.__logger = logger
        self.__plug_controller = plug_controller

    def handle(self, command: SetPlugStateCommand) -> None:
        """Handle the request to switch the plug on or off."""
        self.__plug_controller.set_state(device_id=command.device_id, on=command.on)
        self.__logger.debug("Plug %s switched %s", command.device_id, "on" if command.on else "off")
