from abc import ABC, abstractmethod
from collections.abc import Callable

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state import PlugState


class PlugStateListener(ABC):
    """Port: discover the plugs on the network and stream their broadcast state.

    The plug broadcasts its state: nothing is ever sent to it. Implementations are synchronous; the Home
    Assistant layer runs them in an executor thread.
    """

    @abstractmethod
    def discover(self, timeout: float) -> list[PlugState]:
        """Listen for `timeout` seconds and return the latest state of each plug found."""
        ...

    @abstractmethod
    def receive_packet(self, timeout: float) -> PlugState:
        """Wait for one frame of the listened-to plug. Raises TimeoutError if none arrives in time."""
        ...

    @abstractmethod
    def open(self) -> None:
        """Bind the socket used by wait_forever. Raises OSError if the port cannot be used."""
        ...

    @abstractmethod
    def wait_forever(self, callback: Callable[[PlugState], None]) -> None:
        """Call the callback for each frame of the plug, until close(). Blocking: run it in its own thread."""
        ...

    @abstractmethod
    def close(self) -> None:
        """Ask wait_forever to stop and free the port."""
        ...
