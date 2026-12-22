import logging
import socket
import threading
import time
from collections.abc import Callable

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state import PlugState
from custom_components.see_time_light_plug.lib.domain.shared.exceptions import SeeTimeValidationException
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_state_listener import PlugStateListener
from custom_components.see_time_light_plug.lib.infrastructure.dtos.see_time.plug_frame_payload import PlugFramePayload

BUFFER_SIZE = 2048
# How often the listening loop checks whether it has to stop
STOP_CHECK_INTERVAL = 1.0


class PlugStateListenerUdp(PlugStateListener):
    """PlugStateListener over UDP, on the standard socket module (no asyncio).

    Frames are matched with the IP address written *inside* the frame, not with the source address of the
    packet: Docker's port forwarding rewrites the latter. With host=None nothing is filtered, which is how
    discover() lists every plug on the network.
    """

    def __init__(self, *, logger: logging.Logger, port: int, host: str | None = None) -> None:
        self._logger = logger
        self._host = host
        self._port = port
        self._socket: socket.socket | None = None
        self._stop_event = threading.Event()

    def discover(self, timeout: float = 6.0) -> list[PlugState]:
        """Listen for `timeout` seconds and return the latest state of each plug found, keyed by MAC address."""

        deadline = time.monotonic() + timeout
        found: dict[str, PlugState] = {}
        with self._create_socket() as sock:
            while (remaining := deadline - time.monotonic()) > 0:
                sock.settimeout(remaining)
                try:
                    data, _ = sock.recvfrom(BUFFER_SIZE)
                except TimeoutError:
                    break
                state = self._decode(data)
                if state is not None:
                    found[state.mac_address] = state
        return list(found.values())

    def receive_packet(self, timeout: float = 5.0) -> PlugState:
        """Wait for one frame of the plug. Raises TimeoutError if none is received within the timeout."""

        deadline = time.monotonic() + timeout
        with self._create_socket() as sock:
            # The timeout covers the whole wait: frames of other devices must not extend it
            while (remaining := deadline - time.monotonic()) > 0:
                sock.settimeout(remaining)
                data, _ = sock.recvfrom(BUFFER_SIZE)
                state = self._parse(data)
                if state is not None:
                    return state

        raise TimeoutError(f"No frame received from {self._host} on UDP port {self._port}")

    def open(self) -> None:
        """Bind the socket used by wait_forever. Raises OSError if the port cannot be used."""

        self._stop_event.clear()
        self._socket = self._create_socket()
        self._socket.settimeout(STOP_CHECK_INTERVAL)
        self._logger.debug("Listening on UDP port %d", self._port)

    def wait_forever(self, callback: Callable[[PlugState], None]) -> None:
        """Call the callback for each frame of the plug, until close() is called.

        Blocking: run it in its own thread, after open().
        """

        if self._socket is None:
            raise RuntimeError("open() must be called before wait_forever()")

        with self._socket as sock:
            while not self._stop_event.is_set():
                try:
                    data, _ = sock.recvfrom(BUFFER_SIZE)
                except TimeoutError:
                    continue
                except OSError as err:
                    self._logger.error("UDP reception error: %s", err)
                    # Do not spin if the error persists
                    self._stop_event.wait(STOP_CHECK_INTERVAL)
                    continue

                state = self._parse(data)
                if state is not None:
                    callback(state)

        self._socket = None
        self._logger.debug("Stopped listening on UDP port %d", self._port)

    def close(self) -> None:
        """Ask wait_forever to stop. It returns, and frees the port, within STOP_CHECK_INTERVAL."""

        self._stop_event.set()

    def _create_socket(self) -> socket.socket:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            # Broadcasts are delivered to every socket bound with SO_REUSEADDR (Linux), so several plugs
            # and the config flow can listen on the same port.
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(("0.0.0.0", self._port))
        except OSError:
            sock.close()
            raise
        return sock

    def _decode(self, data: bytes) -> PlugState | None:
        """Parse a packet into a state. Returns None if it is not a valid frame of a plug."""

        try:
            return PlugFramePayload.to_plug_state(data)
        except SeeTimeValidationException as err:
            self._logger.debug("Ignored packet: %s", err)
            return None

    def _parse(self, data: bytes) -> PlugState | None:
        """Parse a packet, keeping only the frames of the plug this listener is bound to."""

        state = self._decode(data)
        if state is None:
            return None

        if self._host is not None and state.ip_address != self._host:
            self._logger.debug("Ignored frame of another device: %s", state.ip_address)
            return None

        return state
