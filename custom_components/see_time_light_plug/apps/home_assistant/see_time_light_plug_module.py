import logging

from homeassistant.const import EVENT_HOMEASSISTANT_STOP, Platform
from homeassistant.core import Event, HomeAssistant

from custom_components.see_time_light_plug.apps.home_assistant.coordinators.data_coordinator import (
    SeeTimeLightPlugDataCoordinator,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
    SeeTimeLightPlugConfigEntryData,
)
from custom_components.see_time_light_plug.const import CONF_LOG_LEVEL, DEFAULT_LOG_LEVEL, DOMAIN, LogLevelEnum
from custom_components.see_time_light_plug.lib.infrastructure.providers.udp_client import UdpClient


class SeeTimeLightPlugHomeAssistantModule:
    """Build the client and the coordinator, and handle setup and unload."""

    PLATFORMS = [Platform.BINARY_SENSOR, Platform.SENSOR]

    def __init__(self) -> None:
        """
        We can't do anything in the constructor,
        as we need to initialize the module asynchronously in async_setup_entry.
        """
        pass

    async def async_setup_entry(self, *, hass: HomeAssistant, entry: SeeTimeLightPlugConfigEntry) -> bool:
        """Initialize the module. used in async_setup_entry"""

        # Initialize the module
        logger = logging.getLogger("seeTimeLightPlug-home_assistant")

        log_level: LogLevelEnum = entry.options.get(CONF_LOG_LEVEL, DEFAULT_LOG_LEVEL)
        log_level_mapping = {
            LogLevelEnum.DEBUG: logging.DEBUG,
            LogLevelEnum.INFO: logging.INFO,
            LogLevelEnum.WARNING: logging.WARNING,
            LogLevelEnum.ERROR: logging.ERROR,
            LogLevelEnum.CRITICAL: logging.CRITICAL,
        }
        logger.setLevel(log_level_mapping.get(log_level, logging.INFO))

        self.logger = logger

        # Initialize the Home Assistant specific setup
        self.hass = hass
        self.entry = entry

        self.hass.data.setdefault(DOMAIN, {})

        host = self.entry.data["host"]
        port = self.entry.data["port"]

        self.client = UdpClient(logger=logger, host=host, port=port)

        # ✅ store config entry data with reference to the module and coordinators
        self.entry.runtime_data = SeeTimeLightPlugConfigEntryData(
            see_time_light_plug_home_assistant_module=self,
        )

        await self.__load_coordinators()

        # forward setup to the platforms
        await self.hass.config_entries.async_forward_entry_setups(self.entry, self.PLATFORMS)

        # Home Assistant does not unload the entries when it stops: end the listening thread
        self.entry.async_on_unload(
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self.__handle_home_assistant_stop)
        )

        return True

    async def async_unload_entry(self) -> bool:
        """Unload the module."""

        # The coordinator registers its own shutdown on the config entry: it stops the client after this
        return await self.hass.config_entries.async_unload_platforms(self.entry, self.PLATFORMS)

    async def __load_coordinators(self) -> None:
        """Set up all coordinators."""

        self.data_coordinator = SeeTimeLightPlugDataCoordinator(entry=self.entry)
        await self.data_coordinator.async_config_entry_first_refresh()
        await self.data_coordinator.async_start_listening()

    async def __handle_home_assistant_stop(self, _event: Event) -> None:
        await self.data_coordinator.async_shutdown()
