from functools import partial
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.exceptions import HomeAssistantError

from custom_components.see_time_light_plug.apps.home_assistant.entities.base_entity import SeeTimeLightPlugBaseEntity
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.lib.infrastructure.providers.tcp_control_client import (
    PlugControlError,
    TcpControlClient,
)


class PlugSwitch(SeeTimeLightPlugBaseEntity, SwitchEntity):
    """Switch the plug on or off. Added only when the entry has control credentials."""

    _attr_translation_key = "plug"
    _attr_device_class = SwitchDeviceClass.OUTLET

    def __init__(self, entry: SeeTimeLightPlugConfigEntry, control_client: TcpControlClient) -> None:
        super().__init__(entry, key="plug")
        self._control_client = control_client
        # Shown until the next broadcast confirms the command, so the button reacts at once.
        self._optimistic_is_on: bool | None = None

    @property
    def is_on(self) -> bool | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return whether the plug is on, preferring the state the plug last broadcast."""
        frame = self.coordinator.data
        if frame is None:
            return None
        if self._optimistic_is_on is not None:
            if frame.is_on == self._optimistic_is_on:
                self._optimistic_is_on = None
            else:
                return self._optimistic_is_on
        return frame.is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch the plug on."""
        await self._async_set_state(on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the plug off."""
        await self._async_set_state(on=False)

    async def _async_set_state(self, *, on: bool) -> None:
        # Home Assistant does not call a service on an unavailable entity, so a frame is always known here.
        frame = self.coordinator.data
        assert frame is not None

        try:
            await self.hass.async_add_executor_job(
                partial(self._control_client.set_state, device_id=frame.device_id, on=on)
            )
        except PlugControlError as err:
            raise HomeAssistantError(f"could not switch the plug: {err}") from err

        self._optimistic_is_on = on
        self.async_write_ha_state()
