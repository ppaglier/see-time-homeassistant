from typing import TypeVar

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)

TData = TypeVar("TData")


class BaseSeeTimeCoordinator(DataUpdateCoordinator[TData]):
    """Base class for See-Time coordinators: wires the module's hass and logger."""

    def __init__(self, name: str, *, entry: SeeTimeLightPlugConfigEntry) -> None:
        module = entry.runtime_data.see_time_light_plug_home_assistant_module
        super().__init__(
            hass=module.hass,
            logger=module.logger,
            config_entry=entry,
            name=name,
        )
        self._entry = entry
        self._module = module
