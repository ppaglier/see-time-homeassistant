from homeassistant.helpers.device_registry import DeviceInfo

from custom_components.see_time.apps.home_assistant.entities.base_entities.see_time_base_entity import (
    SeeTimeBaseEntity,
)
from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.const import (
    CONF_DEVICE_POWER_OFF,
    CONF_DEVICE_POWER_ON,
    DEFAULT_DEVICE_POWER_OFF,
    DEFAULT_DEVICE_POWER_ON,
    DOMAIN,
)
from custom_components.see_time.lib.domain.plug_management.plugs.plug_state import PlugState


class SeeTimePlugEntity(SeeTimeBaseEntity):
    """Base class of the entities tied to the single plug device."""

    def __init__(self, entry: SeeTimeLightPlugConfigEntry, *, key: str) -> None:
        super().__init__(entry)
        # The config entry unique ID is the MAC address: unlike the IP address, it never changes
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, str(entry.unique_id))},
            name=entry.title,
            manufacturer="See-Time",
        )

    def _get_device_power(self, state: PlugState) -> float:
        """Return the power drawn by the plug itself, in watts, from the values set in the options."""
        options = self._entry.options
        return state.get_device_power(
            when_off=options.get(CONF_DEVICE_POWER_OFF, DEFAULT_DEVICE_POWER_OFF),
            when_on=options.get(CONF_DEVICE_POWER_ON, DEFAULT_DEVICE_POWER_ON),
        )
