import logging
from collections.abc import Mapping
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


# Both optional: without them, the plug is read-only
CREDENTIALS_FIELDS = {probatio.Optional(CONF_USER_ID): str, probatio.Optional(CONF_PASSWORD): str}


def format_user_id(data: Mapping[str, Any]) -> str | None:
    """Return the stored user ID as shown in the forms, or None when there is none."""

    return f"{data[CONF_USER_ID]:08x}" if CONF_USER_ID in data else None


def without_password(user_input: dict[str, Any] | None) -> dict[str, Any]:
    """Return what to show again in a form after an error."""

    return {key: value for key, value in (user_input or {}).items() if key != CONF_PASSWORD}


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
        self._selected: PlugState | None = None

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

    async def __select_plug(self, frame: PlugState) -> config_entries.ConfigFlowResult:
        """Check that the plug is new, then ask for its control credentials."""

        # The MAC address identifies the plug: its IP address may change
        await self.async_set_unique_id(format_mac(frame.mac_address))
        self._abort_if_unique_id_configured(updates=self.__plug_data(frame))
        self._selected = frame
        return await self.async_step_credentials()

    @staticmethod
    def __plug_data(frame: PlugState) -> dict[str, Any]:
        return {"host": str(frame.ip_address), "port": DEFAULT_PORT, "device_id": frame.device_id}

    async def __credentials_data(
        self, user_input: dict[str, Any], frame: PlugState, stored: Mapping[str, Any]
    ) -> dict[str, Any]:
        """Return the credentials to store, verified with the plug unless they are unchanged. Empty when cleared."""

        password_raw, user_id_raw = user_input.get(CONF_PASSWORD), user_input.get(CONF_USER_ID)
        if not password_raw and user_id_raw and user_id_raw == format_user_id(stored):
            # The form never shows the stored password: left empty with the same user ID, it is unchanged
            password_raw = stored.get(CONF_PASSWORD)
        credentials = parse_credentials(password_raw, user_id_raw)
        if credentials is None:
            return {}
        password, user_id = credentials
        if credentials != (stored.get(CONF_PASSWORD), stored.get(CONF_USER_ID)):
            await verify_credentials(
                self.hass,
                host=str(frame.ip_address),
                password=password,
                user_id=user_id,
                device_id=frame.device_id,
            )
        return {CONF_PASSWORD: password, CONF_USER_ID: user_id}

    async def async_step_credentials(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Ask for the optional control credentials, then add the plug. Without them, it is read-only."""

        assert self._selected is not None
        frame = self._selected
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                credentials = await self.__credentials_data(user_input, frame, stored={})
            except FlowError as err:
                errors["base"] = str(err)
            except Exception:
                logger.exception("Unexpected error while verifying the credentials")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=frame.device_name or frame.hostname, data={**self.__plug_data(frame), **credentials}
                )

        return self.async_show_form(
            step_id="credentials",
            data_schema=self.add_suggested_values_to_schema(
                probatio.Schema(CREDENTIALS_FIELDS), without_password(user_input)
            ),
            description_placeholders={"name": frame.device_name or frame.hostname},
            errors=errors,
        )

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
        return await self.__select_plug(self._discovered[choice])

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
                return await self.__select_plug(frame)

        schema = probatio.Schema({probatio.Required("host"): str})
        return self.async_show_form(
            step_id="manual", data_schema=self.add_suggested_values_to_schema(schema, user_input), errors=errors
        )

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Update the IP address or the control credentials of an existing entry."""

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
                try:
                    credentials = await self.__credentials_data(user_input, frame, stored=entry.data)
                except FlowError as err:
                    errors["base"] = str(err)
                except Exception:
                    logger.exception("Unexpected error while verifying the credentials")
                    errors["base"] = "unknown"
                else:
                    self.hass.config_entries.async_update_entry(entry, data={**self.__plug_data(frame), **credentials})
                    return self.async_abort(reason="reconfigure_successful")

        suggested = without_password(user_input) or {
            "host": entry.data["host"],
            CONF_USER_ID: format_user_id(entry.data),
        }
        schema = probatio.Schema({probatio.Required("host"): str, **CREDENTIALS_FIELDS})
        return self.async_show_form(
            step_id="reconfigure", data_schema=self.add_suggested_values_to_schema(schema, suggested), errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return SeeTimeLightPlugOptionsFlowHandler(config_entry)


class SeeTimeLightPlugOptionsFlowHandler(config_entries.OptionsFlow):
    """Options: the log level, and the power of the plug itself."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> config_entries.ConfigFlowResult:
        """Handle options flow."""

        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = self._config_entry.options
        power_selector = NumberSelector(
            NumberSelectorConfig(
                min=0, max=MAX_DEVICE_POWER, step=0.01, unit_of_measurement="W", mode=NumberSelectorMode.BOX
            )
        )
        schema = probatio.Schema(
            {
                probatio.Optional(
                    CONF_LOG_LEVEL,
                    default=options.get(CONF_LOG_LEVEL, DEFAULT_LOG_LEVEL),
                ): probatio.In([option.value for option in LogLevelEnum]),
                probatio.Optional(
                    CONF_DEVICE_POWER_OFF,
                    default=options.get(CONF_DEVICE_POWER_OFF, DEFAULT_DEVICE_POWER_OFF),
                ): power_selector,
                probatio.Optional(
                    CONF_DEVICE_POWER_ON,
                    default=options.get(CONF_DEVICE_POWER_ON, DEFAULT_DEVICE_POWER_ON),
                ): power_selector,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
