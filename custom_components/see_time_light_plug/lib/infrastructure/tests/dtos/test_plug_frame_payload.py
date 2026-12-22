"""Tests for the parsing of the broadcast frames into a PlugState."""

from binascii import crc_hqx

import pytest

from custom_components.see_time_light_plug.lib.domain.shared.exceptions import SeeTimeValidationException
from custom_components.see_time_light_plug.lib.domain.tests.frame_factory import (
    FRAME_OFF,
    FRAME_ON,
    FRAME_WITH_LOAD,
    build_frame,
)
from custom_components.see_time_light_plug.lib.infrastructure.dtos.see_time.plug_frame_payload import PlugFramePayload


@pytest.mark.unit
def test_parse_captured_frame() -> None:
    """Test every known field on a frame captured from a real plug."""

    state = PlugFramePayload.to_plug_state(FRAME_ON)

    assert state.is_on is True
    assert state.device_name == "Prise connecté"
    assert state.hostname == "STPlug_83ED"
    assert state.ip_address == "192.168.1.70"
    assert state.mac_address == "68:C6:3A:98:83:ED"
    assert state.device_id == 0x5A242000
    assert state.power == 0


@pytest.mark.unit
def test_parse_plug_switched_off() -> None:
    """Test the state of a plug switched off."""

    assert PlugFramePayload.to_plug_state(FRAME_OFF).is_on is False


@pytest.mark.unit
def test_parse_power() -> None:
    """Test the power, on a frame captured with a device connected."""

    state = PlugFramePayload.to_plug_state(FRAME_WITH_LOAD)
    assert state.is_on is True
    assert state.power == 908.814


@pytest.mark.unit
def test_parse_hostname_without_known_prefix() -> None:
    """Test that a hostname with another prefix does not shift the next fields."""

    data = bytearray(build_frame(is_on=True))
    data[96:111] = b"Other".ljust(15, b"\x00")
    data[-4:-2] = crc_hqx(bytes(data[:-4]), 0x1021).to_bytes(2, "little")

    state = PlugFramePayload.to_plug_state(bytes(data))
    assert state.hostname == "Other"
    assert state.is_on is True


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

    with pytest.raises(SeeTimeValidationException):
        PlugFramePayload.to_plug_state(data)


@pytest.mark.unit
def test_parse_rejects_wrong_length() -> None:
    """Test that the length written in the frame must match its size."""

    body = FRAME_ON[:-4] + b"\x00"
    with pytest.raises(SeeTimeValidationException, match="length"):
        PlugFramePayload.to_plug_state(body + crc_hqx(body, 0x1021).to_bytes(2, "little") + b"\x00\x00")
