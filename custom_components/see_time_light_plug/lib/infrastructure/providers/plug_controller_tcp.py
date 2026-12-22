import logging
import socket
import time
from binascii import crc_hqx
from collections.abc import Callable

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

from custom_components.see_time_light_plug.lib.domain.shared.exceptions import (
    SeeTimeAuthenticationException,
    SeeTimeConnectionException,
    SeeTimeControlException,
)
from custom_components.see_time_light_plug.lib.domain.shared.providers.plug_controller import PlugController

# Seed of the CRC-16 used everywhere in the protocol (same as the broadcast frames).
CRC_SEED = 0x1021
# The frame header is a fixed block; the body length field counts the header, the payload and the trailer.
HEADER_LENGTH = 40
TRAILER_LENGTH = 4
# The outbound trailer is signed with 32 zero bytes (the key the plug uses for its own frames is unknown).
TRAILER_KEY = bytes(32)

# Business codes of the frames exchanged on the control channel.
BUSINESS_CODE_HANDSHAKE = 0x00A6
BUSINESS_CODE_LOGIN = 0x00A1
BUSINESS_CODE_CONTROL = 0x0201

# The plug encrypts the password field of the control frame with AES-192-ECB and this fixed key.
CONTROL_PASSWORD_KEY = b"OGE201600000000000000000"
PASSWORD_FIELD_LENGTH = 32

# resetVersion of the device, sent in the login frame.
RESET_VERSION = 12

DEFAULT_CONTROL_PORT = 10000
# A login and a control each get one round-trip; the whole exchange is well under a second on a LAN.
DEFAULT_TIMEOUT = 5.0
BUFFER_SIZE = 2048

# The plug sometimes drops a connection opened right after a previous one closed: try once more.
MAX_ATTEMPTS = 2
RETRY_DELAY = 0.5


def _le(value: int, size: int) -> bytes:
    """Little-endian bytes of an unsigned integer."""
    return value.to_bytes(size, "little")


def _crc16(data: bytes) -> int:
    """CRC-16 CCITT used by the protocol."""
    return crc_hqx(data, CRC_SEED)


class PlugControllerTcp(PlugController):
    """PlugController over TCP, independent of Home Assistant.

    The plug accepts commands on TCP port 10000. Each command opens a short-lived connection, logs in with a
    nonce challenge, sends the switch frame, then closes: the plug broadcasts its new state on UDP by itself.

    Synchronous (standard ``socket``): the Home Assistant layer runs it in an executor thread.
    """

    def __init__(
        self,
        *,
        logger: logging.Logger,
        host: str,
        password: str,
        user_id: int,
        port: int = DEFAULT_CONTROL_PORT,
        timeout: float = DEFAULT_TIMEOUT,
    ) -> None:
        self._logger = logger
        self._host = host
        self._password = password
        self._user_id = user_id
        self._port = port
        self._timeout = timeout

    def set_state(self, *, device_id: int, on: bool) -> None:
        """Switch the plug on or off. Raises SeeTimeControlException if the plug refuses the command."""

        def command(sock: socket.socket) -> None:
            self._login(sock, device_id)
            self._send(sock, self._build_control_frame(device_id=device_id, on=on))
            answer = self._read_frame(sock, BUSINESS_CODE_CONTROL)
            status = answer[15]
            if status != 0x00:
                raise SeeTimeControlException(f"the plug refused the command (status {status:#04x})")

        self._run(command)
        self._logger.debug("Plug switched %s", "on" if on else "off")

    def verify_credentials(self, *, device_id: int) -> None:
        """Log in and disconnect, without touching the state. Raises SeeTimeAuthenticationException if it fails."""

        self._run(lambda sock: self._login(sock, device_id))
        self._logger.debug("Credentials accepted by the plug")

    def _run(self, action: Callable[[socket.socket], None]) -> None:
        """Open a connection and run the action on it, retrying once if the transport drops."""

        for attempt in range(MAX_ATTEMPTS):
            try:
                with self._connect() as sock:
                    action(sock)
                return
            except SeeTimeConnectionException:
                # The credentials and the command are not at fault here: a fresh connection usually works.
                if attempt + 1 >= MAX_ATTEMPTS:
                    raise
                self._logger.debug("Retrying after a dropped connection to the plug")
                time.sleep(RETRY_DELAY)

    def _connect(self) -> socket.socket:
        try:
            sock = socket.create_connection((self._host, self._port), timeout=self._timeout)
        except OSError as err:
            raise SeeTimeConnectionException(f"cannot reach the plug at {self._host}:{self._port}: {err}") from err
        sock.settimeout(self._timeout)
        return sock

    def _login(self, sock: socket.socket, device_id: int) -> None:
        """Run the nonce handshake and the login. Raises SeeTimeAuthenticationException on rejection."""

        self._send(sock, self._build_handshake_frame(device_id))
        handshake = self._read_frame(sock, BUSINESS_CODE_HANDSHAKE)
        nonce = handshake[HEADER_LENGTH : HEADER_LENGTH + 32]

        self._send(sock, self._build_login_frame(nonce, device_id))
        answer = self._read_frame(sock, BUSINESS_CODE_LOGIN)
        status = answer[15]
        if status != 0x00:
            raise SeeTimeAuthenticationException(f"the plug rejected the login (status {status:#04x})")

    def _build_handshake_frame(self, device_id: int) -> bytes:
        """Build the a6 frame that asks the plug for a login nonce."""
        return self._build_frame(
            business_code=BUSINESS_CODE_HANDSHAKE,
            serial=0x03FF,
            relation_id=bytes(6),
            payload=device_id.to_bytes(4, "big"),
        )

    def _build_login_frame(self, nonce: bytes, device_id: int) -> bytes:
        """Build the a1 login frame, whose dynamic code answers the nonce challenge."""
        dynamic_code = _le(_crc16(_le(self._user_id, 4) + nonce + self._password.encode()), 2)
        payload = _le(RESET_VERSION, 2) + _le(self._user_id, 4) + dynamic_code + bytes(30) + bytes(1)
        return self._build_frame(
            business_code=BUSINESS_CODE_LOGIN,
            serial=1000,
            relation_id=_le(device_id, 4) + bytes(2),
            payload=payload,
        )

    def _build_control_frame(self, *, device_id: int, on: bool) -> bytes:
        """Build the switch frame. The password field is AES-192 encrypted, the last byte is the state."""
        payload = (
            device_id.to_bytes(4, "big")
            + _le(self._user_id, 4)
            + self._encrypt_password()
            + bytes([0x01, 0x02, 0x00, 0x00])
            + bytes([0x01 if on else 0x00])
        )
        return self._build_frame(
            business_code=BUSINESS_CODE_CONTROL,
            serial=52,
            relation_id=b"\x00" + _le(self._user_id, 4) + b"\x00",
            payload=payload,
        )

    def _encrypt_password(self) -> bytes:
        """AES-192-ECB of the password, zero-padded to 32 bytes."""
        plaintext = self._password.encode()[:PASSWORD_FIELD_LENGTH].ljust(PASSWORD_FIELD_LENGTH, b"\x00")
        encryptor = Cipher(algorithms.AES(CONTROL_PASSWORD_KEY), modes.ECB()).encryptor()  # noqa: S305
        return encryptor.update(plaintext) + encryptor.finalize()

    def _build_frame(self, *, business_code: int, serial: int, relation_id: bytes, payload: bytes) -> bytes:
        """Assemble a frame: header, payload, then the double CRC-16 trailer."""
        header = (
            b"\xfe\xf0"
            + bytes(2)  # length, filled in below
            + bytes([3, 5])  # protocol version
            + _le(business_code, 2)
            + bytes(4)  # session: zero works for a direct connection
            + _le(serial, 2)
            + bytes([0x01, 0x00])  # message type, error code
            + bytes(2)  # control property
            + relation_id
            + _le(int(time.time()), 4)
            + bytes(10)  # extension
            + b"\xf0\xfe"
        )
        body = bytearray(header + payload)
        total_length = len(body) + TRAILER_LENGTH
        body[2:4] = _le(total_length, 2)

        first = _le(_crc16(bytes(body)), 2)
        second = _le(_crc16(first + TRAILER_KEY), 2)
        return bytes(body) + first + second

    def _send(self, sock: socket.socket, frame: bytes) -> None:
        try:
            sock.sendall(frame)
        except OSError as err:
            raise SeeTimeConnectionException(f"sending a frame to the plug failed: {err}") from err

    def _read_frame(self, sock: socket.socket, business_code: int) -> bytes:
        """Read until a complete frame of the expected business code arrives, ignoring any other frame."""

        deadline = time.monotonic() + self._timeout
        buffer = bytearray()
        while True:
            for frame in self._extract_frames(buffer):
                if int.from_bytes(frame[6:8], "little") == business_code:
                    return frame

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SeeTimeConnectionException(
                    f"no answer {business_code:#06x} from the plug within {self._timeout}s"
                )
            sock.settimeout(remaining)
            try:
                chunk = sock.recv(BUFFER_SIZE)
            except OSError as err:
                raise SeeTimeConnectionException(f"reading the plug answer failed: {err}") from err
            if not chunk:
                raise SeeTimeConnectionException("the plug closed the connection before answering")
            buffer += chunk

    @staticmethod
    def _extract_frames(buffer: bytearray) -> list[bytes]:
        """Pull every complete frame out of the buffer, leaving any partial frame in place."""

        frames: list[bytes] = []
        while len(buffer) >= HEADER_LENGTH and buffer[0:2] == b"\xfe\xf0":
            length = int.from_bytes(buffer[2:4], "little")
            if length < HEADER_LENGTH + TRAILER_LENGTH or length > len(buffer):
                break
            frames.append(bytes(buffer[:length]))
            del buffer[:length]
        return frames
