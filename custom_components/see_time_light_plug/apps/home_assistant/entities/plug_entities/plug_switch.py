from functools import partial
from typing import Any

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity
from homeassistant.exceptions import HomeAssistantError

from custom_components.see_time_light_plug.apps.home_assistant.entities.base_entities.see_time_plug_entity import (
    SeeTimePlugEntity,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.lib.application.plug_management.commands.set_plug_state_command import (
    SetPlugStateCommand,
)
from custom_components.see_time_light_plug.lib.domain.shared.exceptions import SeeTimeException


class PlugSwitch(SeeTimePlugEntity, SwitchEntity):
    """Switch the plug on or off. Added only when the entry has control credentials."""

    _attr_translation_key = "plug"
    _attr_device_class = SwitchDeviceClass.OUTLET

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry, key="plug")
        self._module = entry.runtime_data.see_time_light_plug_home_assistant_module
        # Shown until the next broadcast confirms the command, so the button reacts at once.
        self._optimistic_is_on: bool | None = None

    @property
    def is_on(self) -> bool | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return whether the plug is on, preferring the state the plug last broadcast."""
        state = self.coordinator.data
        if state is None:
            return None
        if self._optimistic_is_on is not None:
            if state.is_on == self._optimistic_is_on:
                self._optimistic_is_on = None
            else:
                return self._optimistic_is_on
        return state.is_on

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Switch the plug on."""
        await self._async_set_state(on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Switch the plug off."""
        await self._async_set_state(on=False)

    async def _async_set_state(self, *, on: bool) -> None:
        # Home Assistant does not call a service on an unavailable entity, so a frame is always known here.
        state = self.coordinator.data
        assert state is not None

        # The platform only adds this entity when control credentials are configured.
        handler = self._module.set_plug_state_handler
        assert handler is not None

        try:
            await self.hass.async_add_executor_job(
                partial(handler.handle, SetPlugStateCommand(device_id=state.device_id, on=on))
            )
        except SeeTimeException as err:
            raise HomeAssistantError(f"could not switch the plug: {err}") from err

        self._optimistic_is_on = on
        self.async_write_ha_state()
