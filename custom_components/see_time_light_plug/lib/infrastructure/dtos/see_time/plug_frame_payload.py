from binascii import crc_hqx
from ipaddress import IPv4Address

from custom_components.see_time_light_plug.lib.domain.plug_management.plugs.plug_state import PlugState
from custom_components.see_time_light_plug.lib.domain.shared.exceptions import SeeTimeValidationException

MAGIC_NUMBER = b"\xfe\xf0"
CRC_SIZE = 4
CRC_SEED = 0x1021
MIN_LENGTH = 155

# Byte offsets of the known fields in the broadcast frame (see docs/protocol.md).
OFFSET_DATA_LENGTH = 2
OFFSET_DEVICE_ID = 18  # 4 bytes, big-endian (same order as the control frames)
OFFSET_DEVICE_NAME = 42  # 32 bytes
OFFSET_IP_ADDRESS = 77  # 4 bytes
OFFSET_MAC_ADDRESS = 81  # 6 bytes
OFFSET_HOSTNAME = 96  # 15 bytes
OFFSET_IS_ON = 135  # 1 byte
OFFSET_POWER = 143  # 3 bytes, little-endian, milliwatts


class PlugFramePayload:
    """Parses and validates a raw broadcast frame, and maps it to a domain PlugState."""

    @staticmethod
    def to_plug_state(data: bytes) -> PlugState:
        """Parse a packet into a PlugState. Raises SeeTimeValidationException if it is not a valid frame."""

        if len(data) < MIN_LENGTH:
            raise SeeTimeValidationException(f"Frame too short: {len(data)} bytes (minimum {MIN_LENGTH}).")
        if not data.startswith(MAGIC_NUMBER):
            raise SeeTimeValidationException(f"Unknown frame: it does not start with {MAGIC_NUMBER.hex().upper()}.")

        data_length = int.from_bytes(data[OFFSET_DATA_LENGTH : OFFSET_DATA_LENGTH + 2], byteorder="little")
        if data_length != len(data):
            raise SeeTimeValidationException(f"Inconsistent frame length: {data_length} announced, {len(data)} read.")

        # Only the first half of the checksum is verifiable: a CRC-16 of the rest of the frame.
        # The second half depends on a key the plug does not share.
        expected_crc = crc_hqx(data[:-CRC_SIZE], CRC_SEED).to_bytes(2, byteorder="little")
        if data[-CRC_SIZE:-2] != expected_crc:
            raise SeeTimeValidationException("Corrupt frame: wrong CRC.")

        mac_bytes = data[OFFSET_MAC_ADDRESS : OFFSET_MAC_ADDRESS + 6]
        mac_address = ":".join(f"{byte:02X}" for byte in mac_bytes)

        return PlugState(
            device_id=int.from_bytes(data[OFFSET_DEVICE_ID : OFFSET_DEVICE_ID + 4], byteorder="big"),
            device_name=data[OFFSET_DEVICE_NAME : OFFSET_DEVICE_NAME + 32].rstrip(b"\x00").decode("utf-8", "ignore"),
            hostname=data[OFFSET_HOSTNAME : OFFSET_HOSTNAME + 15].rstrip(b"\x00").decode("utf-8", "ignore"),
            ip_address=str(IPv4Address(data[OFFSET_IP_ADDRESS : OFFSET_IP_ADDRESS + 4])),
            mac_address=mac_address,
            is_on=bool(data[OFFSET_IS_ON]),
            power=int.from_bytes(data[OFFSET_POWER : OFFSET_POWER + 3], byteorder="little") / 1000.0,
        )
