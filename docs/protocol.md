# Plug protocol

The protocol is **not publicly documented**. This page records what is known, from frames captured on one plug (`STPlug_83ED`).

The frames look like those of Switcher devices, documented by [aioswitcher](https://github.com/TomerFi/aioswitcher): same `FEF0` prefix, same UDP port 20003 ("type 2" devices), same position of the name, IP and MAC addresses. The device type of this plug (`0102`) is not in its list.

## Transport

- UDP broadcast to `255.255.255.255:20003`, about every 1.5 seconds.
- The plug also accepts TCP connections on port 10000, the port of "type 2" Switcher devices. It is probably the control port. Not used, nothing was ever sent to it.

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
