"""See-Time Light Plug integration for Home Assistant."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers.typing import ConfigType

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.apps.home_assistant.see_time_light_plug_module import (
    SeeTimeLightPlugHomeAssistantModule,
)
from custom_components.see_time_light_plug.const import CONFIG_SCHEMA

PLATFORMS = SeeTimeLightPlugHomeAssistantModule.PLATFORMS

__all__ = ["CONFIG_SCHEMA"]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the SeeTimeLightPlug component."""

    return True


async def async_setup_entry(hass: HomeAssistant, entry: SeeTimeLightPlugConfigEntry) -> bool:
    """Set up SeeTimeLightPlug from a config entry."""

    home_assistant_module = SeeTimeLightPlugHomeAssistantModule()
    setup_ok = await home_assistant_module.async_setup_entry(hass=hass, entry=entry)

    if setup_ok:

        async def _update_listener(hass: HomeAssistant, entry: SeeTimeLightPlugConfigEntry) -> None:
            """Handle options updates by reloading the config entry."""
            await hass.config_entries.async_reload(entry.entry_id)

        entry.async_on_unload(entry.add_update_listener(_update_listener))

    return setup_ok


async def async_unload_entry(hass: HomeAssistant, entry: SeeTimeLightPlugConfigEntry) -> bool:
    """Unload a config entry."""

    return await entry.runtime_data.see_time_light_plug_home_assistant_module.async_unload_entry()
