"""Integration tests of the control client against a fake plug, with real sockets on the loopback interface."""

import logging
import socket
import threading
from collections.abc import Generator

import pytest

from custom_components.see_time_light_plug.lib.domain.shared.exceptions import (
    SeeTimeAuthenticationException,
    SeeTimeConnectionException,
    SeeTimeControlException,
)
from custom_components.see_time_light_plug.lib.infrastructure.providers.plug_controller_tcp import (
    PlugControllerTcp,
)

pytestmark = [pytest.mark.integration, pytest.mark.enable_socket]

USER_ID = 0x1A2B3C4D
DEVICE_ID = 0x5A242000


def _make_response(business_code: int, *, status: int = 0x00, payload: bytes = b"") -> bytes:
    """Build a minimal answer frame of the plug (the client does not check its trailer)."""
    header = bytearray(40)
    header[0:2] = b"\xfe\xf0"
    header[4:6] = bytes([4, 0])
    header[6:8] = business_code.to_bytes(2, "little")
    header[15] = status
    header[38:40] = b"\xf0\xfe"
    body = bytearray(header + payload)
    body[2:4] = (len(body) + 4).to_bytes(2, "little")
    return bytes(body) + bytes(4)


class FakePlug:
    """A loopback TCP server that mimics the handshake, login and control answers of the plug."""

    def __init__(
        self, *, login_status: int = 0x00, control_status: int = 0x00, drop_first: bool = False, silent: bool = False
    ) -> None:
        self.login_status = login_status
        self.control_status = control_status
        self.drop_first = drop_first
        self.silent = silent
        self.control_frames: list[bytes] = []
        self._stop = threading.Event()
        self._server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._server.bind(("127.0.0.1", 0))
        self._server.listen(5)
        self._server.settimeout(0.2)
        self.port = int(self._server.getsockname()[1])
        self._connections = 0
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._server.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            self._connections += 1
            with conn:
                if self.drop_first and self._connections == 1:
                    continue  # close at once: the client should retry
                self._handle(conn)

    def _handle(self, conn: socket.socket) -> None:
        conn.settimeout(0.2)
        buffer = bytearray()
        while not self._stop.is_set():
            try:
                chunk = conn.recv(2048)
            except TimeoutError:
                continue
            except OSError:
                return
            if not chunk:
                return
            buffer += chunk
            for frame in PlugControllerTcp._extract_frames(buffer):
                self._respond(conn, frame)

    def _respond(self, conn: socket.socket, frame: bytes) -> None:
        if self.silent:
            return
        business_code = int.from_bytes(frame[6:8], "little")
        if business_code == 0x00A6:
            conn.sendall(_make_response(0x00A6, payload=bytes(range(32))))
        elif business_code == 0x00A1:
            conn.sendall(_make_response(0x00A1, status=self.login_status))
        elif business_code == 0x0201:
            self.control_frames.append(frame)
            conn.sendall(_make_response(0x0201, status=self.control_status))

    def close(self) -> None:
        self._stop.set()
        self._server.close()
        self._thread.join(2)


@pytest.fixture
def plug(socket_enabled: None) -> Generator[FakePlug]:
    """Return a fake plug that accepts everything, torn down after the test."""
    server = FakePlug()
    try:
        yield server
    finally:
        server.close()


def _client(plug: FakePlug, *, timeout: float = 1.0) -> PlugControllerTcp:
    return PlugControllerTcp(
        logger=logging.getLogger("test"),
        host="127.0.0.1",
        password="test-password",
        user_id=USER_ID,
        port=plug.port,
        timeout=timeout,
    )


def test_set_state_logs_in_then_controls(plug: FakePlug) -> None:
    """Test that a command reaches the plug, carrying the requested state."""

    _client(plug).set_state(device_id=DEVICE_ID, on=True)

    assert len(plug.control_frames) == 1
    assert plug.control_frames[0][-5] == 0x01  # the state byte, on


def test_verify_credentials_sends_no_command(plug: FakePlug) -> None:
    """Test that verifying the credentials logs in without touching the state."""

    _client(plug).verify_credentials(device_id=DEVICE_ID)

    assert plug.control_frames == []


def test_wrong_credentials_raise_authentication_error() -> None:
    """Test that a login the plug rejects raises an authentication error."""

    plug = FakePlug(login_status=0x10)
    try:
        with pytest.raises(SeeTimeAuthenticationException):
            _client(plug).set_state(device_id=DEVICE_ID, on=True)
        assert plug.control_frames == []  # never got as far as the command
    finally:
        plug.close()


def test_refused_command_raises_control_error() -> None:
    """Test that a command the plug acknowledges with a non-zero status raises, and is not an auth error."""

    plug = FakePlug(control_status=0x07)
    try:
        with pytest.raises(SeeTimeControlException) as caught:
            _client(plug).set_state(device_id=DEVICE_ID, on=False)
        assert not isinstance(caught.value, SeeTimeAuthenticationException)
    finally:
        plug.close()


def test_retries_after_a_dropped_connection() -> None:
    """Test that a connection dropped before the answer is retried, so the command still goes through."""

    plug = FakePlug(drop_first=True)
    try:
        _client(plug).set_state(device_id=DEVICE_ID, on=True)
        assert len(plug.control_frames) == 1
    finally:
        plug.close()


def test_times_out_when_the_plug_stays_silent() -> None:
    """Test that a plug that never answers is reported as a connection error."""

    plug = FakePlug(silent=True)
    try:
        with pytest.raises(SeeTimeConnectionException):
            _client(plug, timeout=0.3).set_state(device_id=DEVICE_ID, on=True)
    finally:
        plug.close()


def test_unreachable_host_raises_connection_error(plug: FakePlug) -> None:
    """Test that a refused connection is a connection error, after the retry."""

    plug.close()  # nothing listens on the port anymore
    with pytest.raises(SeeTimeConnectionException):
        _client(plug, timeout=0.3).set_state(device_id=DEVICE_ID, on=True)
