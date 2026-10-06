from typing import TYPE_CHECKING

from homeassistant import config_entries

# Prevent circular import for type checking
if TYPE_CHECKING:
    from custom_components.see_time_light_plug.apps.home_assistant.see_time_light_plug_module import (
        SeeTimeLightPlugHomeAssistantModule,
    )


class SeeTimeLightPlugConfigEntryData:
    """Config entry for the SeeTimeLightPlug data"""

    def __init__(
        self,
        *,
        see_time_light_plug_home_assistant_module: "SeeTimeLightPlugHomeAssistantModule",
    ) -> None:
        self.see_time_light_plug_home_assistant_module = see_time_light_plug_home_assistant_module


SeeTimeLightPlugConfigEntry = config_entries.ConfigEntry[SeeTimeLightPlugConfigEntryData]
