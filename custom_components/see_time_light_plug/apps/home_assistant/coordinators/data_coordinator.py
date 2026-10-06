from typing import Any

from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame


class SeeTimeLightPlugDataCoordinator(DataUpdateCoordinator[SmartPlugFrame | None]):
    """Coordinator to handle push data from SeeTimeLightPlug."""

    def __init__(
        self,
        *,
        entry: SeeTimeLightPlugConfigEntry,
    ) -> None:
        self._see_time_light_plug_home_assistant_module = entry.runtime_data.see_time_light_plug_home_assistant_module
        self._logger = self._see_time_light_plug_home_assistant_module.logger
        super().__init__(
            hass=self._see_time_light_plug_home_assistant_module.hass,
            logger=self._see_time_light_plug_home_assistant_module.logger,
            name="see_time_light_plug",
        )

    async def _async_update_data(self) -> SmartPlugFrame | None:
        """Retourne la dernière trame connue (nécessaire pour satisfaire DataUpdateCoordinator)."""
        return self.data

    async def async_setup(self) -> None:
        """Démarre l'écoute continue des trames UDP en tâche de fond."""

        def handle_new_packet(data: bytes, addr: tuple[str, int]) -> None:
            try:
                frame = SmartPlugFrame.from_raw_data(data)
                self.async_set_updated_data(frame)
            except Exception as e:
                self._logger.error("Erreur de parsing de trame : %s", e)

        async def _run_listener() -> Any:
            await self.hass.async_add_executor_job(
                self._see_time_light_plug_home_assistant_module.client.wait_forever,
                handle_new_packet,
            )

        # Lance la boucle synchrone d'écoute dans un thread executor en arrière-plan
        self.config_entry.async_create_background_task(
            self.hass,
            _run_listener(),
            "see_time_light_plug_udp_listener",
        )

    async def async_shutdown(self) -> None:
        """Arrête le client UDP proprement lors du déchargement."""
        self._see_time_light_plug_home_assistant_module.client.close()
