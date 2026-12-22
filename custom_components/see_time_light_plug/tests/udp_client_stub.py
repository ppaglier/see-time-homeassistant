"""Stub of the UDP client for the end-to-end tests."""

import threading
from collections.abc import Callable

from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame


class UdpClientStub:
    """Same interface as UdpClient, fed by the tests. The listening loop runs in a real thread."""

    def __init__(self) -> None:
        self.frame: SmartPlugFrame | None = None
        self.discovered: list[SmartPlugFrame] | None = None
        self.receive_error: Exception | None = None
        self.open_error: OSError | None = None
        self.is_listening = False
        self._callback: Callable[[SmartPlugFrame], None] | None = None
        self._ready = threading.Event()
        self._stop = threading.Event()

    def discover(self, timeout: float = 6.0) -> list[SmartPlugFrame]:
        """Return the plugs the test exposes (self.frame by default)."""
        if self.discovered is not None:
            return list(self.discovered)
        return [self.frame] if self.frame is not None else []

    def receive_packet(self, timeout: float = 5.0) -> SmartPlugFrame:
        """Return the frame given by the test."""
        if self.receive_error is not None:
            raise self.receive_error
        assert self.frame is not None
        return self.frame

    def open(self) -> None:
        """Prepare the listening loop."""
        if self.open_error is not None:
            raise self.open_error
        self._stop.clear()
        self._ready.clear()

    def wait_forever(self, callback: Callable[[SmartPlugFrame], None]) -> None:
        """Block until close()."""
        self._callback = callback
        self.is_listening = True
        self._ready.set()
        self._stop.wait()
        self.is_listening = False

    def close(self) -> None:
        """Stop the listening loop."""
        self._stop.set()

    def push(self, frame: SmartPlugFrame) -> None:
        """Simulate a frame. Call it from another thread than the event loop, like the real client."""
        assert self._ready.wait(2)
        assert self._callback is not None
        self._callback(frame)
