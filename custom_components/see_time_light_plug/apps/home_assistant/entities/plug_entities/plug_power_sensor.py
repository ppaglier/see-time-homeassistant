from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfPower

from custom_components.see_time_light_plug.apps.home_assistant.entities.base_entities.see_time_plug_entity import (
    SeeTimePlugEntity,
)
from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)


class PlugPowerSensor(SeeTimePlugEntity, SensorEntity):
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
        state = self.coordinator.data
        return state.power if state is not None else None
