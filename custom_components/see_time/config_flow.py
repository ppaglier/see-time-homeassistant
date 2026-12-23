import logging
from functools import partial
from ipaddress import IPv4Address
from typing import Any

import probatio
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.device_registry import format_mac
from homeassistant.helpers.selector import NumberSelector, NumberSelectorConfig, NumberSelectorMode

from custom_components.see_time.const import (
    CONF_DEVICE_POWER_OFF,
    CONF_DEVICE_POWER_ON,
    CONF_LOG_LEVEL,
    CONF_PASSWORD,
    CONF_USER_ID,
    CONFIG_FLOW_TIMEOUT,
    DEFAULT_DEVICE_POWER_OFF,
    DEFAULT_DEVICE_POWER_ON,
    DEFAULT_LOG_LEVEL,
    DEFAULT_PORT,
    DISCOVERY_TIMEOUT,
    DOMAIN,
    MAX_DEVICE_POWER,
    LogLevelEnum,
)
from custom_components.see_time.lib.application.plug_management.commands.verify_credentials_command import (  # noqa: E501
    VerifyCredentialsCommand,
)
from custom_components.see_time.lib.application.plug_management.handlers.verify_credentials_handler import (  # noqa: E501
    VerifyCredentialsHandler,
)
from custom_components.see_time.lib.domain.plug_management.plugs.plug_state import PlugState
from custom_components.see_time.lib.domain.shared.exceptions import (
    SeeTimeAuthenticationException,
    SeeTimeException,
)
from custom_components.see_time.lib.infrastructure.providers.plug_controller_tcp import PlugControllerTcp
from custom_components.see_time.lib.infrastructure.providers.plug_state_listener_udp import (
    PlugStateListenerUdp,
)

logger = logging.getLogger("seeTimeLightPlug-home_assistant")

# Sentinel entry in the discovery list: "my plug is not shown, let me type its address".
MANUAL = "manual"


class FlowError(HomeAssistantError):
    """Carries a key of the error section in strings.json, to show in the current form."""


def parse_credentials(password_raw: str | None, user_id_raw: str | None) -> tuple[str, int] | None:
    """Normalize the optional control credentials. None when both are empty; raises FlowError when invalid."""

    password = (password_raw or "").strip()
    user_id = (user_id_raw or "").strip()
    if not password and not user_id:
        return None
    if not password or not user_id:
        raise FlowError("incomplete_credentials")
    try:
        return password, int(user_id.removeprefix("0x").removeprefix("0X"), 16)
    except ValueError as err:
        raise FlowError("invalid_user_id") from err


async def verify_credentials(hass: Any, *, host: str, password: str, user_id: int, device_id: int) -> None:
    """Log in to the control channel to check the credentials. Does not change the state of the plug."""

    controller = PlugControllerTcp(logger=logger, host=host, password=password, user_id=user_id)
    handler = VerifyCredentialsHandler(logger=logger, plug_controller=controller)
    try:
        await hass.async_add_executor_job(partial(handler.handle, VerifyCredentialsCommand(device_id=device_id)))
    except SeeTimeAuthenticationException as err:
        raise FlowError("invalid_auth") from err
    except SeeTimeException as err:
        logger.error("Control channel unreachable: %s", err)
        raise FlowError("control_unreachable") from err


class SeeTimeLightPlugConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for See-Time."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered: dict[str, PlugState] = {}

    async def __receive_frame(self, *, host: str) -> PlugState:
        """Validate a host by waiting for one of its frames."""

        try:
            ip_address = IPv4Address(host)
        except ValueError as err:
            raise FlowError("invalid_host") from err

        client = PlugStateListenerUdp(logger=logger, host=str(ip_address), port=DEFAULT_PORT)
        try:
            return await self.hass.async_add_executor_job(client.receive_packet, CONFIG_FLOW_TIMEOUT)
        except TimeoutError as err:
            raise FlowError("cannot_connect") from err
        except OSError as err:
            logger.error("Unable to listen on UDP port %d: %s", DEFAULT_PORT, err)
            raise FlowError("port_unavailable") from err

    async def __create_entry(self, frame: PlugState) -> config_entries.ConfigFlowResult:
        """Create a read-only entry for a plug. Control credentials are added later, in the options."""

        data = {"host": str(frame.ip_address), "port": DEFAULT_PORT, "device_id": frame.device_id}
        # The MAC address identifies the plug: its IP address may change
        await self.async_set_unique_id(format_mac(frame.mac_address))
        self._abort_if_unique_id_configured(updates=data)
        return self.async_create_entry(title=frame.device_name or frame.hostname, data=data)

    def __discovery_schema(self) -> probatio.Schema:
        """Dropdown of the plugs found on the network, plus a checkbox to type an address instead."""

        plugs = {
            key: f"{frame.device_name or frame.hostname} ({frame.ip_address})"
            for key, frame in self._discovered.items()
        }
        return probatio.Schema(
            {
                probatio.Optional("plug"): probatio.In(plugs),
                probatio.Optional("manual", default=False): bool,
            }
        )

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Discover the plugs on the network and let the user pick one."""

        if user_input is None:
            client = PlugStateListenerUdp(logger=logger, port=DEFAULT_PORT)
            try:
                frames = await self.hass.async_add_executor_job(client.discover, DISCOVERY_TIMEOUT)
            except OSError as err:
                logger.error("Discovery failed on UDP port %d: %s", DEFAULT_PORT, err)
                frames = []
            self._discovered = {format_mac(frame.mac_address): frame for frame in frames}
            if not self._discovered:
                return await self.async_step_manual()
            return self.async_show_form(step_id="user", data_schema=self.__discovery_schema())

        if user_input.get("manual"):
            return await self.async_step_manual()

        choice = user_input.get("plug")
        if not choice or choice not in self._discovered:
            return self.async_show_form(
                step_id="user", data_schema=self.__discovery_schema(), errors={"base": "select_plug"}
            )
        return await self.__create_entry(self._discovered[choice])

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Add a plug by typing its IP address, when discovery did not find it."""

        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                frame = await self.__receive_frame(host=user_input["host"].strip())
            except FlowError as err:
                errors["base"] = str(err)
            except Exception:
                logger.exception("Unexpected error while validating the plug")
                errors["base"] = "unknown"
            else:
                return await self.__create_entry(frame)

        schema = probatio.Schema({probatio.Required("host"): str})
        return self.async_show_form(
            step_id="manual", data_schema=self.add_suggested_values_to_schema(schema, user_input), errors=errors
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Update the IP address of an existing entry, for example after it changed."""

        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()

        if user_input is not None:
            try:
                frame = await self.__receive_frame(host=user_input["host"].strip())
            except FlowError as err:
                errors["base"] = str(err)
            except Exception:
                logger.exception("Unexpected error while validating the plug")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(format_mac(frame.mac_address))
                self._abort_if_unique_id_mismatch(reason="wrong_device")
                self.hass.config_entries.async_update_entry(
                    entry, data={**entry.data, "host": str(frame.ip_address), "device_id": frame.device_id}
                )
                return self.async_abort(reason="reconfigure_successful")

        suggested = user_input or {"host": entry.data["host"]}
        schema = probatio.Schema({probatio.Required("host"): str})
        return self.async_show_form(
            step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(schema, suggested), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return SeeTimeLightPlugOptionsFlowHandler(config_entry)


class SeeTimeLightPlugOptionsFlowHandler(config_entries.OptionsFlow):
    """Options: the log level, the power of the plug itself, and the credentials that enable the on/off switch."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def __device_id(self) -> int:
        """The plug's device id, stored since it was added, or read from a fresh frame for older entries."""

        device_id = self._config_entry.data.get("device_id")
        if device_id is not None:
            return int(device_id)
        client = PlugStateListenerUdp(logger=logger, host=self._config_entry.data["host"], port=DEFAULT_PORT)
        frame = await self.hass.async_add_executor_job(client.receive_packet, CONFIG_FLOW_TIMEOUT)
        return frame.device_id

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Handle options flow."""

        errors: dict[str, str] = {}
        entry = self._config_entry
        stored_credentials = (entry.data.get(CONF_PASSWORD), entry.data.get(CONF_USER_ID))
        stored_user_id = f"{entry.data[CONF_USER_ID]:08x}" if CONF_USER_ID in entry.data else None

        if user_input is not None:
            data = {key: value for key, value in entry.data.items() if key not in (CONF_PASSWORD, CONF_USER_ID)}
            try:
                password_raw, user_id_raw = user_input.get(CONF_PASSWORD), user_input.get(CONF_USER_ID)
                if not password_raw and user_id_raw and user_id_raw == stored_user_id:
                    # The form never shows the stored password: left empty with the same user ID, it is unchanged
                    password_raw = entry.data.get(CONF_PASSWORD)
                credentials = parse_credentials(password_raw, user_id_raw)
                if credentials is not None and credentials != stored_credentials:
                    password, user_id = credentials
                    await verify_credentials(
                        self.hass,
                        host=entry.data["host"],
                        password=password,
                        user_id=user_id,
                        device_id=await self.__device_id(),
                    )
                if credentials is not None:
                    data[CONF_PASSWORD], data[CONF_USER_ID] = credentials
            except FlowError as err:
                errors["base"] = str(err)
            except Exception:
                logger.exception("Unexpected error while saving the options")
                errors["base"] = "unknown"

            if not errors:
                self.hass.config_entries.async_update_entry(entry, data=data)
                return self.async_create_entry(
                    data={key: user_input[key] for key in (CONF_LOG_LEVEL, CONF_DEVICE_POWER_OFF, CONF_DEVICE_POWER_ON)}
                )

        power_selector = NumberSelector(
            NumberSelectorConfig(
                min=0, max=MAX_DEVICE_POWER, step=0.01, unit_of_measurement="W", mode=NumberSelectorMode.BOX
            )
        )

        schema = probatio.Schema(
            {
                probatio.Optional(
                    CONF_LOG_LEVEL,
                    default=entry.options.get(CONF_LOG_LEVEL, DEFAULT_LOG_LEVEL),
                ): probatio.In([option.value for option in LogLevelEnum]),
                probatio.Optional(
                    CONF_DEVICE_POWER_OFF,
                    default=entry.options.get(CONF_DEVICE_POWER_OFF, DEFAULT_DEVICE_POWER_OFF),
                ): power_selector,
                probatio.Optional(
                    CONF_DEVICE_POWER_ON,
                    default=entry.options.get(CONF_DEVICE_POWER_ON, DEFAULT_DEVICE_POWER_ON),
                ): power_selector,
                probatio.Optional(CONF_USER_ID): str,
                probatio.Optional(CONF_PASSWORD): str,
            }
        )
        # After an error, show again what was entered, except the password
        suggested = {CONF_USER_ID: stored_user_id} if user_input is None else {**user_input, CONF_PASSWORD: None}
        return self.async_show_form(
            step_id="init", data_schema=self.add_suggested_values_to_schema(schema, suggested), errors=errors
        )
