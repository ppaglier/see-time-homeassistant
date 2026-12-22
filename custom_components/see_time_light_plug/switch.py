from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.plug_entities.plug_switch import PlugSwitch

# One command at a time: the plug accepts a single control connection at once.
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SeeTimeLightPlugConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the See-Time switch, only when control credentials are configured."""

    module = entry.runtime_data.see_time_light_plug_home_assistant_module
    if module.set_plug_state_handler is None:
        return

    async_add_entities([PlugSwitch(entry)])
