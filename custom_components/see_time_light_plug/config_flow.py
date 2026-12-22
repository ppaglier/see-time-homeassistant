import logging
from ipaddress import IPv4Address
from typing import Any

import probatio
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import format_mac

from custom_components.see_time_light_plug.const import (
    CONF_LOG_LEVEL,
    CONFIG_FLOW_TIMEOUT,
    DEFAULT_LOG_LEVEL,
    DEFAULT_PORT,
    DOMAIN,
    LogLevelEnum,
)
from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame
from custom_components.see_time_light_plug.lib.infrastructure.providers.udp_client import UdpClient

logger = logging.getLogger("seeTimeLightPlug-home_assistant")


class SeeTimeLightPlugConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for See-Time Light Plug."""

    VERSION = 1

    class ConfigFlowError(HomeAssistantError):
        """Error shown in the form. Its message is a key of config.error in strings.json."""

    def __get_schema(self, *, host: str | None = None, port: int = DEFAULT_PORT) -> probatio.Schema:
        """Get the schema for the user input form."""

        return probatio.Schema(
            {
                probatio.Required("host", default=host or probatio.UNDEFINED): str,
                probatio.Required("port", default=port): probatio.All(int, probatio.Range(min=1, max=65535)),
            }
        )

    async def __receive_frame(self, *, host: str, port: int) -> SmartPlugFrame:
        """Validate the user input by waiting for a frame of the plug."""

        try:
            ip_address = IPv4Address(host)
        except ValueError as err:
            raise self.ConfigFlowError("invalid_host") from err

        client = UdpClient(logger=logger, host=str(ip_address), port=port)
        try:
            return await self.hass.async_add_executor_job(client.receive_packet, CONFIG_FLOW_TIMEOUT)
        except TimeoutError as err:
            raise self.ConfigFlowError("cannot_connect") from err
        except OSError as err:
            logger.error("Unable to listen on UDP port %d: %s", port, err)
            raise self.ConfigFlowError("port_unavailable") from err

    async def __validate_input(self, user_input: dict[str, Any], errors: dict[str, str]) -> SmartPlugFrame | None:
        """Return the frame received from the plug, or None after filling the errors."""

        user_input["host"] = user_input["host"].strip()
        try:
            return await self.__receive_frame(host=user_input["host"], port=user_input["port"])
        except self.ConfigFlowError as err:
            errors["base"] = str(err)
        except Exception:
            logger.exception("Unexpected error while validating the plug")
            errors["base"] = "unknown"
        return None

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Handle the initial step of the config flow."""
        errors: dict[str, str] = {}

        if user_input is not None:
            frame = await self.__validate_input(user_input, errors)
            if frame is not None:
                # The MAC address identifies the plug: its IP address may change
                await self.async_set_unique_id(format_mac(frame.mac_address))
                self._abort_if_unique_id_configured(updates=user_input)
                return self.async_create_entry(title=frame.device_name or frame.hostname, data=user_input)

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(self.__get_schema(), user_input),
            errors=errors,
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Handle reconfiguration of an existing entry, for example after a change of IP address."""
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            frame = await self.__validate_input(user_input, errors)
            if frame is not None:
                await self.async_set_unique_id(format_mac(frame.mac_address))
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                # The update listener of the entry reloads it
                self.hass.config_entries.async_update_entry(entry, data=user_input)
                return self.async_abort(reason="reconfigure_successful")

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(
                self.__get_schema(host=entry.data["host"], port=entry.data["port"]), user_input
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return SeeTimeLightPlugOptionsFlowHandler(config_entry)


class SeeTimeLightPlugOptionsFlowHandler(config_entries.OptionsFlow):
    """Options flow for SeeTimeLightPlug."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict | None = None) -> config_entries.ConfigFlowResult:
        """Handle options flow."""
        if user_input is not None:
            return self.async_create_entry(title=f"{self.config_entry.title} config", data=user_input)

        data_schema = probatio.Schema(
            {
                # Log level option
                probatio.Optional(
                    CONF_LOG_LEVEL,
                    default=self._config_entry.options.get(CONF_LOG_LEVEL, DEFAULT_LOG_LEVEL),
                ): probatio.In([option.value for option in LogLevelEnum]),
            }
        )

        return self.async_show_form(step_id="init", data_schema=data_schema)
