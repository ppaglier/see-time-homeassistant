import logging
from functools import partial
from ipaddress import IPv4Address
from typing import Any

import probatio
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import format_mac

from custom_components.see_time_light_plug.const import (
    CONF_LOG_LEVEL,
    CONF_PASSWORD,
    CONF_USER_ID,
    CONFIG_FLOW_TIMEOUT,
    DEFAULT_LOG_LEVEL,
    DEFAULT_PORT,
    DOMAIN,
    LogLevelEnum,
)
from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame
from custom_components.see_time_light_plug.lib.infrastructure.providers.tcp_control_client import (
    PlugAuthenticationError,
    PlugControlError,
    TcpControlClient,
)
from custom_components.see_time_light_plug.lib.infrastructure.providers.udp_client import UdpClient

logger = logging.getLogger("seeTimeLightPlug-home_assistant")


class SeeTimeLightPlugConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for See-Time Light Plug."""

    VERSION = 1

    class ConfigFlowError(HomeAssistantError):
        """Error shown in the form. Its message is a key of config.error in strings.json."""

    def __get_schema(self) -> probatio.Schema:
        """Get the schema for the user input form. Credentials are optional: without them, the plug is read-only."""

        return probatio.Schema(
            {
                probatio.Required("host"): str,
                probatio.Required("port", default=DEFAULT_PORT): probatio.All(int, probatio.Range(min=1, max=65535)),
                probatio.Optional(CONF_PASSWORD): str,
                probatio.Optional(CONF_USER_ID): str,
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

    async def __verify_credentials(self, *, host: str, password: str, user_id: int, device_id: int) -> None:
        """Log in to the control channel to check the credentials. Does not change the state of the plug."""

        client = TcpControlClient(logger=logger, host=host, password=password, user_id=user_id)
        try:
            await self.hass.async_add_executor_job(partial(client.verify_credentials, device_id=device_id))
        except PlugAuthenticationError as err:
            raise self.ConfigFlowError("invalid_auth") from err
        except PlugControlError as err:
            logger.error("Control channel unreachable: %s", err)
            raise self.ConfigFlowError("control_unreachable") from err

    async def __build_entry_data(
        self, user_input: dict[str, Any], frame: SmartPlugFrame, errors: dict[str, str]
    ) -> dict[str, Any] | None:
        """Normalize the input into the data to store, verifying the credentials when they are given."""

        data: dict[str, Any] = {"host": user_input["host"], "port": user_input["port"]}

        password = (user_input.get(CONF_PASSWORD) or "").strip()
        user_id_raw = (user_input.get(CONF_USER_ID) or "").strip()
        if not password and not user_id_raw:
            return data  # read-only: no switch entity
        if not password or not user_id_raw:
            errors["base"] = "incomplete_credentials"
            return None

        try:
            user_id = int(user_id_raw.removeprefix("0x").removeprefix("0X"), 16)
        except ValueError:
            errors["base"] = "invalid_user_id"
            return None

        try:
            await self.__verify_credentials(
                host=data["host"], password=password, user_id=user_id, device_id=frame.device_id
            )
        except self.ConfigFlowError as err:
            errors["base"] = str(err)
            return None

        data[CONF_PASSWORD] = password
        data[CONF_USER_ID] = user_id
        return data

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
                data = await self.__build_entry_data(user_input, frame, errors)
                if data is not None:
                    # The MAC address identifies the plug: its IP address may change
                    await self.async_set_unique_id(format_mac(frame.mac_address))
                    self._abort_if_unique_id_configured(updates=data)
                    return self.async_create_entry(title=frame.device_name or frame.hostname, data=data)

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
                data = await self.__build_entry_data(user_input, frame, errors)
                if data is not None:
                    await self.async_set_unique_id(format_mac(frame.mac_address))
                    self._abort_if_unique_id_mismatch(reason="wrong_device")
                    # The update listener of the entry reloads it
                    self.hass.config_entries.async_update_entry(entry, data=data)
                    return self.async_abort(reason="reconfigure_successful")

        suggested = user_input or {
            "host": entry.data["host"],
            "port": entry.data["port"],
            CONF_USER_ID: f"{entry.data[CONF_USER_ID]:08x}" if CONF_USER_ID in entry.data else "",
        }
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.add_suggested_values_to_schema(self.__get_schema(), suggested),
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
