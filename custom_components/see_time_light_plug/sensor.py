from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.power_sensor import PowerSensor

# The coordinator pushes the updates: entities never fetch anything
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SeeTimeLightPlugConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up See-Time Light Plug sensors from a config entry."""

    async_add_entities([PowerSensor(entry)])
