from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.apps.home_assistant.entities.plug_entities.plug_state_binary_sensor import (
    PlugStateBinarySensor,
)
from custom_components.see_time.apps.home_assistant.entities.remove_entity import remove_entity

# The coordinator pushes the updates: entities never fetch anything
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SeeTimeLightPlugConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the state of the plug, only when there is no switch to show it."""

    module = entry.runtime_data.see_time_home_assistant_module
    if module.set_plug_state_handler is not None:
        remove_entity(hass, entry, Platform.BINARY_SENSOR, PlugStateBinarySensor.KEY)
        return

    async_add_entities([PlugStateBinarySensor(entry)])
