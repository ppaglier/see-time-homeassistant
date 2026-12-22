"""Tests for the parsing of the plug frames."""

from binascii import crc_hqx
from datetime import UTC, datetime
from ipaddress import IPv4Address

import pytest

from custom_components.see_time_light_plug.lib.domain.models import SmartPlugFrame
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import (
    FRAME_OFF,
    FRAME_ON,
    FRAME_WITH_LOAD,
    build_frame,
)


@pytest.mark.unit
def test_parse_captured_frame() -> None:
    """Test every known field on a frame captured from a real plug."""

    frame = SmartPlugFrame.from_raw_data(FRAME_ON)

    assert frame.is_on is True
    assert frame.device_name == "Prise connecté"
    assert frame.hostname == "STPlug_83ED"
    assert frame.ip_address == IPv4Address("192.168.1.70")
    assert frame.mac_address == "68:C6:3A:98:83:ED"
    assert frame.timestamp == datetime(2026, 10, 5, 22, 12, 46, tzinfo=UTC)
    assert frame.data_length == 159
    assert frame.power == 0


@pytest.mark.unit
def test_parse_plug_switched_off() -> None:
    """Test the state of a plug switched off."""

    assert SmartPlugFrame.from_raw_data(FRAME_OFF).is_on is False


@pytest.mark.unit
def test_parse_power() -> None:
    """Test the power, on a frame captured with a device connected."""

    frame = SmartPlugFrame.from_raw_data(FRAME_WITH_LOAD)
    assert frame.is_on is True
    assert frame.power == 908.814


@pytest.mark.unit
def test_parse_hostname_without_known_prefix() -> None:
    """Test that a hostname with another prefix does not shift the next fields."""

    data = bytearray(build_frame(is_on=True))
    data[96:111] = b"Other".ljust(15, b"\x00")
    data[-4:-2] = crc_hqx(bytes(data[:-4]), 0x1021).to_bytes(2, "little")

    frame = SmartPlugFrame.from_raw_data(bytes(data))
    assert frame.hostname == "Other"
    assert frame.is_on is True


@pytest.mark.unit
@pytest.mark.parametrize(
    "data",
    [
        pytest.param(b"", id="empty"),
        pytest.param(FRAME_ON[:100], id="too short"),
        pytest.param(b"\x00\x00" + FRAME_ON[2:], id="wrong magic number"),
        pytest.param(FRAME_ON[:135] + b"\x00" + FRAME_ON[136:], id="corrupted"),
    ],
)
def test_parse_rejects_invalid_frames(data: bytes) -> None:
    """Test that a packet which is not a valid frame is rejected."""

    with pytest.raises(ValueError):
        SmartPlugFrame.from_raw_data(data)


@pytest.mark.unit
def test_parse_rejects_wrong_length() -> None:
    """Test that the length written in the frame must match its size."""

    body = FRAME_ON[:-4] + b"\x00"
    with pytest.raises(ValueError, match="Longueur"):
        SmartPlugFrame.from_raw_data(body + crc_hqx(body, 0x1021).to_bytes(2, "little") + b"\x00\x00")
