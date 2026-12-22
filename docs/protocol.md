# Plug protocol

The protocol is **not publicly documented**. This page records what is known, from frames captured on one plug (`STPlug_83ED`).

The frames look like those of Switcher devices, documented by [aioswitcher](https://github.com/TomerFi/aioswitcher): same `FEF0` prefix, same UDP port 20003 ("type 2" devices), same position of the name, IP and MAC addresses. The device type of this plug (`0102`) is not in its list.

## Transport

- UDP broadcast to `255.255.255.255:20003`, about every 1.5 seconds.
- The plug also accepts TCP connections on port 10000: see [Control](#control-not-working-yet).

## Frame (159 bytes, little-endian)

| Offset | Size | Field | Confidence |
|---|---|---|---|
| 0 | 2 | Magic number `FEF0` | Sure |
| 2 | 2 | Frame length | Sure |
| 12 | 2 | Counter, +4 per frame | Likely. The next two bytes may be its high part |
| 18 | 3 | Device ID | From aioswitcher |
| 24 | 4 | Unix time, UTC | Sure |
| 40 | 1 | Device key | From aioswitcher |
| 42 | 32 | Name, UTF-8, padded with zeros | Sure |
| 74 | 2 | Device type (`0102`) | From aioswitcher |
| 76 | 1 | Sharing disabled | Not verified |
| 77 | 4 | IP address, big-endian | Sure |
| 81 | 6 | MAC address | Sure |
| 96 | 15 | Hostname | Sure |
| 134 | 1 | Unknown: 2 to 5 in the captures | - |
| 135 | 1 | On (`01`) or off (`00`) | Sure |
| 143 | 3 | Power in mW | Sure, see below |
| 155 | 2 | CRC-16 of bytes 0 to 154 (`crc_hqx`, seed `0x1021`) | Sure |
| 157 | 2 | Second checksum, probably keyed | Unknown |

## Power

Bytes 143-145 stay at zero without a load. With a device connected, they moved between 898969 and 937955: about 920 W, which matches the consumption of that device. The unit is therefore the milliwatt.

Bytes 137-138, where the Switcher Heater has its power, stay at zero on this plug.

## Control (not working yet)

The integration cannot switch the plug. This is what was tried on the real plug, over TCP port 10000, with the packets of aioswitcher and no token.

| Request | Answer | Result |
|---|---|---|
| Login, type 2 (`0305 a600`) | 76 bytes, status `00` | Accepted. Bytes 40-55 change on each login, their role is unknown |
| Login, type 1 (`0232 a100`) | 44 bytes, status `6f` | Refused |
| Read the state (`0103`) | 44 bytes, status `11` | Refused in every variant |
| Control, type 1 packet (`0232 0102`) | 44 bytes, status `11` | Refused |
| Control, type 2 packet (`0305 0102`), commands `3723` and `0001` | 44 bytes, status `00` | Acknowledged, but the plug **does not switch** |

The status is byte 15 of the answer. `00` only means that the packet was received: always check the effect in the broadcast.

The missing part is the command code, a token, or both. Do not try command codes at random: some may reset the plug. The safe way is to capture what the mobile app sends when it switches the plug.
