from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfPower

from custom_components.see_time_light_plug.apps.home_assistant.entities.base_entity import SeeTimeLightPlugBaseEntity
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)


class PowerSensor(SeeTimeLightPlugBaseEntity, SensorEntity):
    """Power drawn by the device connected to the plug."""

    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_suggested_display_precision = 1

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry, key="power")

    @property
    def native_value(self) -> float | None:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the power in watts."""
        frame = self.coordinator.data
        return frame.power if frame is not None else None
