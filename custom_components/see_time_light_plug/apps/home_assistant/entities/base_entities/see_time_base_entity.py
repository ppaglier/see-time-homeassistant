from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.see_time_light_plug.apps.home_assistant.coordinators.plug_state import PlugStateCoordinator
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)


class SeeTimeBaseEntity(CoordinatorEntity[PlugStateCoordinator]):
    """Root class of every See-Time entity: reads from the plug-state coordinator."""

    _attr_has_entity_name = True

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry.runtime_data.see_time_light_plug_home_assistant_module.plug_state_coordinator)
        self._entry = entry

    @property
    def available(self) -> bool:
        """Unavailable until the first frame, and when the plug stops sending frames."""
        return super().available and self.coordinator.data is not None
