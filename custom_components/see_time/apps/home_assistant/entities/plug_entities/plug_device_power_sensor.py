from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfPower

from custom_components.see_time.apps.home_assistant.entities.base_entities.see_time_plug_entity import (
    SeeTimePlugEntity,
)
from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)


class PlugDevicePowerSensor(SeeTimePlugEntity, SensorEntity):
    """Power drawn by the plug itself."""

    _attr_translation_key = "device_power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 1

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry, key="device_power")

    @property
    def native_value(self) -> float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the power in watts."""
        state = self.coordinator.data
        return self._get_device_power(state) if state is not None else None
