from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.const import DOMAIN


def remove_entity(hass: HomeAssistant, entry: SeeTimeLightPlugConfigEntry, platform: Platform, key: str) -> None:
    """Remove an entity created by an earlier setup, that the current options no longer provide."""

    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{entry.unique_id}_{key}")
    if entity_id is not None:
        registry.async_remove(entity_id)
