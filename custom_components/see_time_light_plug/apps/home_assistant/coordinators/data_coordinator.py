import asyncio
from datetime import datetime

from homeassistant.core import CALLBACK_TYPE, callback
from homeassistant.exceptions import ConfigEntryNotReady
from homeassistant.helpers.event import async_call_later
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from custom_components.see_time_light_plug.apps.home_assistant.entities.config_entry_data import (
    SeeTimeLightPlugConfigEntry,
)
from custom_components.see_time_light_plug.const import FRAME_TIMEOUT
from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame


class SeeTimeLightPlugDataCoordinator(DataUpdateCoordinator[SmartPlugFrame | None]):
    """Coordinator to handle push data from SeeTimeLightPlug.

    There is no polling: a thread listens to the broadcasts of the plug. Data is None until the first frame.
    """

    def __init__(self, *, entry: SeeTimeLightPlugConfigEntry) -> None:
        module = entry.runtime_data.see_time_light_plug_home_assistant_module
        super().__init__(
            hass=module.hass,
            logger=module.logger,
            config_entry=entry,
            name="see_time_light_plug",
        )
        self._entry = entry
        self._client = module.client
        self._listener_task: asyncio.Task[None] | None = None
        self._cancel_frame_timeout: CALLBACK_TYPE | None = None

    async def _async_update_data(self) -> SmartPlugFrame | None:
        """Return the last known frame: called by the first refresh and by homeassistant.update_entity."""

        if not self.last_update_success:
            raise UpdateFailed("No recent frame received from the plug")
        return self.data

    async def async_start_listening(self) -> None:
        """Start listening to the frames of the plug in a background thread."""

        try:
            await self.hass.async_add_executor_job(self._client.open)
        except OSError as err:
            raise ConfigEntryNotReady(f"Unable to listen on the UDP port: {err}") from err

        async def _run_listener() -> None:
            await self.hass.async_add_executor_job(self._client.wait_forever, self._handle_frame_from_thread)

        self._listener_task = self.hass.async_create_background_task(
            _run_listener(), "see_time_light_plug_udp_listener"
        )
        self._restart_frame_timeout()

    async def async_shutdown(self) -> None:
        """Stop listening, and wait for the UDP port to be released."""

        await super().async_shutdown()
        self._client.close()
        self._stop_frame_timeout()
        if self._listener_task is not None:
            task, self._listener_task = self._listener_task, None
            await task

    def _handle_frame_from_thread(self, frame: SmartPlugFrame) -> None:
        """Hand over a frame to the event loop. Called from the listening thread."""

        self.hass.loop.call_soon_threadsafe(self._handle_frame, frame)

    @callback
    def _handle_frame(self, frame: SmartPlugFrame) -> None:
        if self._shutdown_requested:
            return
        if not self.last_update_success:
            self.logger.info("The plug is sending frames again")
        self._restart_frame_timeout()
        self.async_set_updated_data(frame)

    @callback
    def _restart_frame_timeout(self) -> None:
        self._stop_frame_timeout()
        self._cancel_frame_timeout = async_call_later(self.hass, FRAME_TIMEOUT, self._handle_frame_timeout)

    @callback
    def _stop_frame_timeout(self) -> None:
        if self._cancel_frame_timeout is not None:
            self._cancel_frame_timeout()
            self._cancel_frame_timeout = None

    @callback
    def _handle_frame_timeout(self, _now: datetime) -> None:
        """Make the entities unavailable: an unplugged device just stops sending frames."""

        self._cancel_frame_timeout = None
        self.async_set_update_error(TimeoutError(f"no frame received for {FRAME_TIMEOUT} seconds"))
