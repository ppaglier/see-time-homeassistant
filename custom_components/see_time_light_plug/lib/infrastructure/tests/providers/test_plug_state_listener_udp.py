"""Tests for the UDP plug-state listener, with real sockets on the loopback interface."""

import logging
import socket
import threading
import time
from collections.abc import Generator
from unittest.mock import MagicMock

import pytest

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state import PlugState
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import PLUG_IP, build_frame
from custom_components.see_time_light_plug.lib.infrastructure.providers.plug_state_listener_udp import (
    PlugStateListenerUdp,
)

pytestmark = [pytest.mark.integration, pytest.mark.enable_socket]


@pytest.fixture
def port(socket_enabled: None) -> int:
    """Return a free UDP port."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("0.0.0.0", 0))
        return int(sock.getsockname()[1])


@pytest.fixture
def client(port: int) -> PlugStateListenerUdp:
    """Return a client listening to the plug."""
    return PlugStateListenerUdp(logger=logging.getLogger("test"), host=PLUG_IP, port=port)


@pytest.fixture
def sender(port: int) -> Generator[socket.socket]:
    """Return a socket connected to the client. Its address is 127.0.0.1, never the one of the plug."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect(("127.0.0.1", port))
        yield sock


def _send_repeatedly(sender: socket.socket, *packets: bytes) -> threading.Event:
    """Send packets until the returned event is set."""
    stop = threading.Event()

    def _run() -> None:
        while not stop.wait(0.02):
            for packet in packets:
                try:
                    sender.send(packet)
                except OSError:
                    pass  # Nobody is listening yet

    threading.Thread(target=_run, daemon=True).start()
    return stop


def test_receive_packet_ignores_the_source_address(client: PlugStateListenerUdp, sender: socket.socket) -> None:
    """Test that the frame is matched with the address it contains, as Docker rewrites the source address."""

    stop = _send_repeatedly(sender, b"garbage", build_frame(ip_address="192.168.1.71"), build_frame(is_on=True))
    try:
        frame = client.receive_packet(timeout=2)
    finally:
        stop.set()

    assert str(frame.ip_address) == PLUG_IP
    assert frame.is_on is True


def test_receive_packet_times_out_despite_other_devices(client: PlugStateListenerUdp, sender: socket.socket) -> None:
    """Test that the frames of another device do not extend the timeout."""

    stop = _send_repeatedly(sender, build_frame(ip_address="192.168.1.71"))
    start = time.monotonic()
    try:
        with pytest.raises(TimeoutError):
            client.receive_packet(timeout=0.3)
    finally:
        stop.set()

    assert time.monotonic() - start < 1


def test_wait_forever_until_closed(client: PlugStateListenerUdp, sender: socket.socket, port: int) -> None:
    """Test that frames are handed over until close(), which frees the port."""

    frames: list[PlugState] = []
    received = threading.Event()

    def _on_frame(frame: PlugState) -> None:
        frames.append(frame)
        received.set()

    client.open()
    thread = threading.Thread(target=client.wait_forever, args=(_on_frame,), daemon=True)
    thread.start()
    sender.send(b"garbage")
    sender.send(build_frame(is_on=True))
    assert received.wait(2)

    client.close()
    thread.join(3)
    assert not thread.is_alive()
    assert [frame.is_on for frame in frames] == [True]
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("0.0.0.0", port))


def test_wait_forever_stops_when_closed_before_it_starts(client: PlugStateListenerUdp) -> None:
    """Test that closing between open() and the start of the thread is not lost."""

    client.open()
    client.close()
    client.wait_forever(MagicMock())


def test_wait_forever_survives_a_reception_error(client: PlugStateListenerUdp) -> None:
    """Test that a socket error is logged and does not end the loop."""

    fake_socket = MagicMock()
    fake_socket.__enter__.return_value = fake_socket
    fake_socket.recvfrom.side_effect = [OSError("boom"), TimeoutError(), (build_frame(), ("", 0))]
    client._socket = fake_socket

    client.wait_forever(lambda _frame: client.close())

    assert fake_socket.recvfrom.call_count == 3


def test_wait_forever_requires_open(client: PlugStateListenerUdp) -> None:
    """Test that the socket must be opened first."""

    with pytest.raises(RuntimeError):
        client.wait_forever(MagicMock())


def test_open_fails_when_the_port_is_used(client: PlugStateListenerUdp, port: int) -> None:
    """Test that a port taken by another program is reported."""

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind(("0.0.0.0", port))
        with pytest.raises(OSError):
            client.open()


def test_discover_lists_each_plug_once(client: PlugStateListenerUdp, sender: socket.socket) -> None:
    """Test that discover returns one frame per plug, whatever address each one carries."""

    stop = _send_repeatedly(
        sender,
        b"garbage",
        build_frame(mac_address="68:c6:3a:00:00:01", ip_address="192.168.1.71"),
        build_frame(mac_address="68:c6:3a:00:00:01", ip_address="192.168.1.71"),
        build_frame(mac_address="68:c6:3a:00:00:02", ip_address="192.168.1.72"),
    )
    try:
        plugs = client.discover(timeout=0.4)
    finally:
        stop.set()

    assert sorted(frame.mac_address for frame in plugs) == ["68:C6:3A:00:00:01", "68:C6:3A:00:00:02"]


def test_discover_returns_nothing_when_silent(client: PlugStateListenerUdp) -> None:
    """Test that discover ends on its timeout when no plug broadcasts."""

    assert client.discover(timeout=0.2) == []
