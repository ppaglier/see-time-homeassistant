from homeassistant.const import UnitOfEnergy

from custom_components.see_time.apps.home_assistant.entities.base_entities.see_time_energy_entity import (
    SeeTimeEnergyEntity,
)
from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.lib.domain.plug_management.plugs.plug_state import PlugState


class PlugDeviceConsumptionSensor(SeeTimeEnergyEntity):
    """Energy used by the plug itself."""

    _attr_translation_key = "device_consumption"
    _attr_native_unit_of_measurement = UnitOfEnergy.WATT_HOUR
    _attr_suggested_display_precision = 1
    _wh_per_unit = 1
    _decimals = 3

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry, key="device_consumption")

    def _get_power(self, state: PlugState) -> float:
        return self._get_device_power(state)
