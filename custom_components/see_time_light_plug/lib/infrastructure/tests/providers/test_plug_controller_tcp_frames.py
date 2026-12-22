"""Unit tests of the frames built by the control client, with sample (non-secret) credentials."""

import logging
from binascii import crc_hqx

import pytest

from custom_components.see_time_light_plug.lib.infrastructure.providers.plug_controller_tcp import (
    BUSINESS_CODE_CONTROL,
    BUSINESS_CODE_LOGIN,
    PlugControllerTcp,
)

pytestmark = pytest.mark.unit

PLUG_PASSWORD = "test-password"
PLUG_USER_ID = 0x1A2B3C4D
PLUG_DEVICE_ID = 0x5A242000

# AES-192-ECB of PLUG_PASSWORD (zero-padded to 32 bytes) with the protocol key, the format the plug accepts.
ENCRYPTED_PASSWORD = bytes.fromhex("ca51223d06b8cedc387e93deb6f31385a436cff65fd6a8c9082a6c1049201a37")


@pytest.fixture
def client() -> PlugControllerTcp:
    """Return a client with the sample credentials."""
    return PlugControllerTcp(
        logger=logging.getLogger("test"), host="192.168.1.70", password=PLUG_PASSWORD, user_id=PLUG_USER_ID
    )


def _first_crc_is_valid(frame: bytes) -> bool:
    """The plug checks the first half of the trailer: a CRC-16 of everything before the trailer."""
    return frame[-4:-2] == crc_hqx(frame[:-4], 0x1021).to_bytes(2, "little")


def test_password_is_encrypted_like_the_app(client: PlugControllerTcp) -> None:
    """Test that the password field matches the AES-192 value the plug accepted."""

    assert client._encrypt_password() == ENCRYPTED_PASSWORD


def test_control_frame_layout(client: PlugControllerTcp) -> None:
    """Test the business code, the length, the payload and the state byte of the control frame."""

    frame = client._build_control_frame(device_id=PLUG_DEVICE_ID, on=True)

    assert frame[0:2] == b"\xfe\xf0"
    assert int.from_bytes(frame[2:4], "little") == len(frame) == 89
    assert int.from_bytes(frame[6:8], "little") == BUSINESS_CODE_CONTROL

    payload = frame[40:-4]
    assert payload[0:4] == PLUG_DEVICE_ID.to_bytes(4, "big")
    assert payload[4:8] == PLUG_USER_ID.to_bytes(4, "little")
    assert payload[8:40] == ENCRYPTED_PASSWORD
    assert payload[40:44] == bytes([0x01, 0x02, 0x00, 0x00])
    assert payload[44] == 0x01  # on
    assert _first_crc_is_valid(frame)


def test_control_frame_off_differs_only_by_the_state_byte(client: PlugControllerTcp) -> None:
    """Test that only the last payload byte tells on from off."""

    on = client._build_control_frame(device_id=PLUG_DEVICE_ID, on=True)
    off = client._build_control_frame(device_id=PLUG_DEVICE_ID, on=False)

    assert on[40:-5] == off[40:-5]
    assert on[-5] == 0x01
    assert off[-5] == 0x00


def test_login_frame_answers_the_nonce(client: PlugControllerTcp) -> None:
    """Test that the login frame carries the reset version, the user id and the nonce-based dynamic code."""

    nonce = bytes(range(32))
    frame = client._build_login_frame(nonce, PLUG_DEVICE_ID)

    assert int.from_bytes(frame[6:8], "little") == BUSINESS_CODE_LOGIN
    payload = frame[40:-4]
    assert int.from_bytes(payload[0:2], "little") == 12  # reset version
    assert payload[2:6] == PLUG_USER_ID.to_bytes(4, "little")
    expected_code = crc_hqx(PLUG_USER_ID.to_bytes(4, "little") + nonce + PLUG_PASSWORD.encode(), 0x1021)
    assert int.from_bytes(payload[6:8], "little") == expected_code
    assert _first_crc_is_valid(frame)
