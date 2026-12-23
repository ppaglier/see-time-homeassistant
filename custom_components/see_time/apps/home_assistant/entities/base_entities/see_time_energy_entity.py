import time
from abc import abstractmethod

from homeassistant.components.sensor import RestoreSensor, SensorDeviceClass, SensorStateClass
from homeassistant.core import callback

from custom_components.see_time.apps.home_assistant.entities.base_entities.see_time_plug_entity import (
    SeeTimePlugEntity,
)
from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.lib.domain.plug_management.plugs.energy_meter import EnergyMeter
from custom_components.see_time.lib.domain.plug_management.plugs.plug_state import PlugState


class SeeTimeEnergyEntity(SeeTimePlugEntity, RestoreSensor):
    """Base class of the energy sensors: adds up a power over time, and keeps the total across restarts."""

    _attr_device_class = SensorDeviceClass.ENERGY
    # Not TOTAL_INCREASING: after a crash the restored total can be slightly lower, which must not count as a new meter
    _attr_state_class = SensorStateClass.TOTAL
    _wh_per_unit: float
    _decimals: int

    def __init__(self, entry: SeeTimeLightPlugConfigEntry, *, key: str) -> None:
        super().__init__(entry, key=key)
        self._meter = EnergyMeter()

    @abstractmethod
    def _get_power(self, state: PlugState) -> float:
        """Return the power to add up, in watts."""

    async def async_added_to_hass(self) -> None:
        """Restore the total, then start counting."""

        await super().async_added_to_hass()
        last_data = await self.async_get_last_sensor_data()
        if last_data is not None and isinstance(last_data.native_value, int | float):
            self._meter.energy_wh = last_data.native_value * self._wh_per_unit
        self._read_power()

    @callback
    def _handle_coordinator_update(self) -> None:
        self._read_power()
        super()._handle_coordinator_update()

    @callback
    def _read_power(self) -> None:
        state = self.coordinator.data
        if state is None or not self.coordinator.last_update_success:
            # The plug is silent, most likely unplugged: do not count this time
            self._meter.pause()
            return
        self._meter.add_reading(self._get_power(state), time.monotonic())

    @property
    def native_value(self) -> float:  # pyright: ignore[reportIncompatibleVariableOverride]
        """Return the total energy."""
        return round(self._meter.energy_wh / self._wh_per_unit, self._decimals)
