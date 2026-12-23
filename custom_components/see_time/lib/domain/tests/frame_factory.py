"""Frames captured from a real plug, and a helper to derive valid variants of them."""

from binascii import crc_hqx
from ipaddress import IPv4Address

PLUG_IP = "192.168.1.70"
PLUG_MAC = "68:c6:3a:98:83:ed"
# The device id carried by the captured frames (broadcast on the network, not a secret).
PLUG_DEVICE_ID = 0x5A242000

FRAME_OFF = bytes.fromhex(
    "fef09f0004000200000000002302010000005a242000000005922a6b00000000000000000000f0fe0c00507269736520636f6e6e6563"
    "74c3a90000000000000000000000000000000000010200c0a8014668c63a9883ed0000000000000003025354506c75675f3833454400"
    "00000000000000000000000000000000000000000204000015000400000000000000000000000000000000000000000b3b2fe3"
)
FRAME_ON = bytes.fromhex(
    "fef09f0004000200000000008745010000005a2420000000de20c46a00000000000000000000f0fe0c00507269736520636f6e6e6563"
    "74c3a90000000000000000000000000000000000010200c0a8014668c63a9883ed0000000000000003025354506c75675f3833454400"
    "00000000000000000000000000000000000000000204000015000301000000000000000000000000000000000000000d52bbe2"
)

# Captured with a device drawing power
FRAME_WITH_LOAD = bytes.fromhex(
    "fef09f000400020000000000070a010000005a2420000000fd942a6b00000000000000000000f0fe0c00507269736520636f6e6e6563"
    "74c3a90000000000000000000000000000000000010200c0a8014668c63a9883ed0000000000000003025354506c75675f3833454400"
    "00000000000000000000000000000000000000000204000015000301000000000000000ede0d0000000000000000007a43797f"
)


def build_frame(
    *,
    is_on: bool = False,
    power_mw: int = 0,
    ip_address: str = PLUG_IP,
    mac_address: str = PLUG_MAC,
    name: str = "Prise connecté",
) -> bytes:
    """Build a valid frame: only the verifiable half of the checksum is recomputed."""

    frame = bytearray(FRAME_OFF)
    frame[42:74] = name.encode().ljust(32, b"\x00")
    frame[77:81] = IPv4Address(ip_address).packed
    frame[81:87] = bytes.fromhex(mac_address.replace(":", ""))
    frame[135] = is_on
    frame[143:146] = power_mw.to_bytes(3, "little")
    frame[-4:-2] = crc_hqx(bytes(frame[:-4]), 0x1021).to_bytes(2, "little")
    return bytes(frame)
