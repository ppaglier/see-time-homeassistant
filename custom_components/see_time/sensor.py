from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from custom_components.see_time.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time.apps.home_assistant.entities.plug_entities.plug_device_consumption_sensor import (
    PlugDeviceConsumptionSensor,
)
from custom_components.see_time.apps.home_assistant.entities.plug_entities.plug_device_power_sensor import (
    PlugDevicePowerSensor,
)
from custom_components.see_time.apps.home_assistant.entities.plug_entities.plug_energy_sensor import (
    PlugEnergySensor,
)
from custom_components.see_time.apps.home_assistant.entities.plug_entities.plug_power_sensor import (
    PlugPowerSensor,
)

# The coordinator pushes the updates: entities never fetch anything
PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: SeeTimeLightPlugConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up See-Time sensors from a config entry."""

    async_add_entities(
        [
            PlugPowerSensor(entry),
            PlugEnergySensor(entry),
            PlugDevicePowerSensor(entry),
            PlugDeviceConsumptionSensor(entry),
        ]
    )
