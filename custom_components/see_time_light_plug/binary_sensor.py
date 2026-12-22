from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.plug_entities.plug_state_binary_sensor import (
    PlugStateBinarySensor,
)

# The coordinator pushes the updates: entities never fetch anything
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SeeTimeLightPlugConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up See-Time binary sensors from a config entry."""

    async_add_entities([PlugStateBinarySensor(entry)])
