"""In-memory PlugStateListener for the end-to-end tests. The listening loop runs in a real thread."""

import threading
from collections.abc import Callable

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state import PlugState
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_state_listener import PlugStateListener


class PlugStateListenerStub(PlugStateListener):
    """Same interface as PlugStateListenerUdp, fed by the tests."""

    def __init__(self) -> None:
        self.state: PlugState | None = None
        self.discovered: list[PlugState] | None = None
        self.receive_error: Exception | None = None
        self.open_error: OSError | None = None
        self.is_listening = False
        self._callback: Callable[[PlugState], None] | None = None
        self._ready = threading.Event()
        self._stop = threading.Event()

    def discover(self, timeout: float = 6.0) -> list[PlugState]:
        """Return the plugs the test exposes (self.state by default)."""
        if self.discovered is not None:
            return list(self.discovered)
        return [self.state] if self.state is not None else []

    def receive_packet(self, timeout: float = 5.0) -> PlugState:
        """Return the state given by the test."""
        if self.receive_error is not None:
            raise self.receive_error
        assert self.state is not None
        return self.state

    def open(self) -> None:
        """Prepare the listening loop."""
        if self.open_error is not None:
            raise self.open_error
        self._stop.clear()
        self._ready.clear()

    def wait_forever(self, callback: Callable[[PlugState], None]) -> None:
        """Block until close()."""
        self._callback = callback
        self.is_listening = True
        self._ready.set()
        self._stop.wait()
        self.is_listening = False

    def close(self) -> None:
        """Stop the listening loop."""
        self._stop.set()

    def push(self, state: PlugState) -> None:
        """Simulate a frame. Call it from another thread than the event loop, like the real listener."""
        assert self._ready.wait(2)
        assert self._callback is not None
        self._callback(state)
