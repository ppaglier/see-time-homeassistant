from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity

from custom_components.see_time_light_plug.apps.home_assistant.entities.base_entities.see_time_plug_entity import (
    SeeTimePlugEntity,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)


class PlugStateBinarySensor(SeeTimePlugEntity, BinarySensorEntity):
    """Whether the plug is switched on."""

    _attr_translation_key = "is_on"
    _attr_device_class = BinarySensorDeviceClass.POWER

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry, key="is_on")

    @property
    def is_on(self) -> bool | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the state of the plug."""
        state = self.coordinator.data
        return state.is_on if state is not None else None
