from homeassistant.helpers.device_registry import DeviceInfo

from custom_components.see_time_light_plug.apps.home_assistant.entities.base_entities.see_time_base_entity import (
    SeeTimeBaseEntity,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.const import DOMAIN


class SeeTimePlugEntity(SeeTimeBaseEntity):
    """Base class of the entities tied to the single plug device."""

    def __init__(self, entry: SeeTimeLightPlugConfigEntry, *, key: str) -> None:
        super().__init__(entry)
        # The config entry unique ID is the MAC address: unlike the IP address, it never changes
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))},
            name=entry.title,
            manufacturer="See-Time",
        )
