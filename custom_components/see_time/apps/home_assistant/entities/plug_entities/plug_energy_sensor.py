from homeassistant.const import UnitOfEnergy

from custom_components.see_time.apps.home_assistant.entities.base_entities.see_time_energy_entity import (
    SeeTimeEnergyEntity,
)
from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.lib.domain.plug_management.plugs.plug_state import PlugState


class PlugEnergySensor(SeeTimeEnergyEntity):
    """Energy used by the device connected to the plug."""

    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_suggested_display_precision = 2
    _wh_per_unit = 1000
    _decimals = 5

    def __init__(self, entry: SeeTimeLightPlugConfigEntry) -> None:
        super().__init__(entry, key="energy")

    def _get_power(self, state: PlugState) -> float:
        return state.power
