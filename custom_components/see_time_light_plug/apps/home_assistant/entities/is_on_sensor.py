from homeassistant.components.sensor import SensorEntity
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from propcache.api import cached_property

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.const import DOMAIN


class IsOnSensor(CoordinatorEntity, SensorEntity):
    """Select entity for See_time_light_plug program."""

    _attr_translation_key = "program_select"
    _attr_icon = "mdi:calendar-clock"

    __none_program_option = "internal_program-none"

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        """Initialize the program select entity."""
        super().__init__(entry.runtime_data.see_time_light_plug_home_assistant_module.data_coordinator)
        self._see_time_light_plug_module = entry.runtime_data.see_time_light_plug_home_assistant_module
        # Unique id for Home Assistant
        self._attr_unique_id = entry.data["host"]

        self._attr_device_info: DeviceInfo = DeviceInfo(  # pyright: ignore[reportIncompatibleVariableOverride]
            identifiers={(DOMAIN, entry.data["host"])},
        )

    @property
    def unique_internal_name(self) -> str:
        """Return a unique internal name for the entity."""
        return f"programs_{self._attr_unique_id}"

    @cached_property
    def has_entity_name(self) -> bool:
        return True

    # ------------------------------------------------------------------
    # Availability handling
    # ------------------------------------------------------------------
    @cached_property
    def available(self) -> bool:  # pyright: ignore[reportIncompatibleMethodOverride]
        """Return if entity is available."""
        data = self.coordinator.data
        return data is not None and self.coordinator.last_update_success

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""

        data = self._see_time_light_plug_module.data_coordinator.data
        if data is None:
            self._see_time_light_plug_module.logger.warning(
                "Aucune trame reçue depuis la prise. L'entité IsOnSensor ne peut pas être mise à jour."
            )
            return

        new_value = data.is_on
        if self.native_value == new_value:
            return

        self._attr_native_value = new_value
        self.async_write_ha_state()
