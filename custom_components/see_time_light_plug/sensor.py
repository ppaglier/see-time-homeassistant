from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.is_on_sensor import IsOnSensor

# Limit parallel updates (the DataUpdateCoordinator already centralizes calls)
PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SeeTimeLightPlugConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up See-Time Light Plug sensors from a config entry."""

    see_time_light_plug_home_assistant_module = entry.runtime_data.see_time_light_plug_home_assistant_module

    all_entities: dict[str, CoordinatorEntity] = {
        "is_on": IsOnSensor(entry),
    }
    async_add_entities(all_entities.values(), update_before_add=True)
    see_time_light_plug_home_assistant_module.logger.info(
        f"Added {len(all_entities)} See-Time Light Plug sensor entities: {list(all_entities.keys())}"
    )
