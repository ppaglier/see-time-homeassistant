import asyncio
import logging

import probatio
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError

from custom_components.see_time_light_plug.const import CONF_LOG_LEVEL, DEFAULT_LOG_LEVEL, DOMAIN, LogLevelEnum
from custom_components.see_time_light_plug.lib.infrastructure.providers.udp_client import UdpClient


class SeeTimeLightPlugConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow for See-Time Light Plug."""

    VERSION = 1
    CONNECTION_CLASS = config_entries.CONN_CLASS_LOCAL_POLL

    class ConfigFlowError(HomeAssistantError):
        """Base error for the config flow."""

    class ConnectionError(ConfigFlowError):
        """Raised when unable to connect."""

    def __get_host_input(self, input: dict | None) -> str | None:
        """Extract host from config entry data."""
        if input is None:
            return None
        host = input.get("host")
        if isinstance(host, str):
            return host
        return None

    def __get_port_input(self, input: dict | None) -> int | None:
        """Extract port from config entry data."""
        if input is None:
            return None
        port = input.get("port")
        if isinstance(port, int):
            return port
        return None

    def __get_schema(self, *, host: str = "192.168.1.70", port: int = 20003) -> probatio.Schema:
        """Get the schema for the user input form."""

        return probatio.Schema(
            {
                probatio.Required("host", default=host): str,
                probatio.Required("port", default=port): int,
            }
        )

    async def __validate_input(self, *, host: str | None, port: int | None) -> None:
        """Validate provided user input by listening for a UDP packet."""

        if not host or not port:
            raise self.ConfigFlowError("missing_fields")

        # client = UdpClient(logger=logging.getLogger("seeTimeLightPlug-home_assistant"), host=host, port=port)
        # try:
        #     # Exécution non bloquante de receive_packet dans l'executor de HA
        #     await self.hass.async_add_executor_job(client.receive_packet, 5.0)
        # except asyncio.TimeoutError as err:
        #     raise self.ConnectionError("cannot_connect") from err

    async def async_step_user(self, user_input: dict | None = None) -> config_entries.ConfigFlowResult:
        """Handle the initial step of the config flow."""
        errors: dict[str, str] = {}

        host = self.__get_host_input(user_input)
        port = self.__get_port_input(user_input)

        if user_input is not None:
            try:
                await self.__validate_input(host=host, port=port)
            except self.ConnectionError:
                errors["base"] = "cannot_connect"
            except self.ConfigFlowError as err:
                errors["base"] = str(err)
            except Exception:
                errors["base"] = "unknown"

            if not errors:
                await self.async_set_unique_id(host)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=f"{host}:{port}",
                    data={"host": host, "port": port},
                )

        return self.async_show_form(step_id="user", data_schema=self.__get_schema(), errors=errors)

    async def async_step_reconfigure(self, user_input: dict | None = None) -> config_entries.ConfigFlowResult:
        """Handle reconfiguration of an existing entry."""
        errors: dict[str, str] = {}

        host = self.__get_host_input(user_input)
        port = self.__get_port_input(user_input)

        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])  # pyright: ignore[reportTypedDictNotRequiredAccess]
        assert entry is not None

        if user_input is not None:
            try:
                await self.__validate_input(host=host, port=port)
            except self.ConnectionError:
                errors["base"] = "cannot_connect"
            except self.ConfigFlowError as err:
                errors["base"] = str(err)
            except Exception:
                errors["base"] = "unknown"

            if not errors:
                self.hass.config_entries.async_update_entry(
                    entry,
                    title=entry.title,
                    data={"host": host, "port": port},
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reconfigure_successful")

        return self.async_show_form(
            step_id="reconfigure",
            data_schema=self.__get_schema(host=entry.data["host"], port=entry.data["port"]),
            errors=errors,
        )

    async def async_step_reauth(self, user_input: dict | None = None) -> config_entries.ConfigFlowResult:  # noqa: D401
        """Handle a reauthentication flow.

        Triggered automatically when the existing credentials become invalid.
        If successful, update the existing entry and abort with a success reason.
        """
        errors: dict[str, str] = {}

        host = self.__get_host_input(user_input)
        port = self.__get_port_input(user_input)

        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])  # pyright: ignore[reportTypedDictNotRequiredAccess]
        assert entry is not None

        if user_input is not None:
            try:
                await self.__validate_input(host=host, port=port)
            except self.ConnectionError:
                errors["base"] = "cannot_connect"
            except self.ConfigFlowError as err:
                errors["base"] = str(err)
            except Exception:
                errors["base"] = "unknown"

            if not errors:
                # Update existing entry with new credentials
                self.hass.config_entries.async_update_entry(
                    entry,
                    title=entry.title,
                    data={"host": host, "port": port},
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth",
            data_schema=self.__get_schema(host=entry.data["host"], port=entry.data["port"]),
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
