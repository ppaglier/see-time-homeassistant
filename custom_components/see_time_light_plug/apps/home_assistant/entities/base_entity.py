from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.see_time_light_plug.apps.home_assistant.coordinators.data_coordinator import (
    SeeTimeLightPlugDataCoordinator,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.const import DOMAIN


class SeeTimeLightPlugBaseEntity(CoordinatorEntity[SeeTimeLightPlugDataCoordinator]):
    """Base class of the entities of a plug."""

    _attr_has_entity_name = True

    def __init__(self, entry: SeeTimeLightPlugConfigEntry, *, key: str) -> None:
        super().__init__(entry.runtime_data.see_time_light_plug_home_assistant_module.data_coordinator)
        # The config entry unique ID is the MAC address: unlike the IP address, it never changes
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))},
            name=entry.title,
            manufacturer="See-Time",
        )

    @property
    def available(self) -> bool:
        """Unavailable until the first frame, and when the plug stops sending frames."""
        return super().available and self.coordinator.data is not None
