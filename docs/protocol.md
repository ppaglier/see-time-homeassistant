# Plug protocol

The protocol is **not publicly documented**. This page records what is known, from frames captured on one plug (`STPlug_83ED`).

The frames look like those of Switcher devices, documented by [aioswitcher](https://github.com/TomerFi/aioswitcher): same `FEF0` prefix, same UDP port 20003 ("type 2" devices), same position of the name, IP and MAC addresses. The device type of this plug (`0102`) is not in its list.

## Transport

- UDP broadcast to `255.255.255.255:20003`, about every 1.5 seconds.
- The plug also accepts TCP connections on port 10000, used to switch it: see [Control](#control).

## Frame (159 bytes, little-endian)

| Offset | Size | Field | Confidence |
|---|---|---|---|
| 0 | 2 | Magic number `FEF0` | Sure |
| 2 | 2 | Frame length | Sure |
| 12 | 2 | Counter, +4 per frame | Likely. The next two bytes may be its high part |
| 18 | 4 | Device ID, big-endian | Verified: the control frames carry it, in the same byte order |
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

## Control

The plug can be switched over TCP port 10000. This was recovered by capturing what the mobile app sends, then
reproducing it; it is verified on the real plug. It needs two secrets that are **not** on the network: the device
**password** and the **user ID** the plug is paired with. Without them the integration stays read-only.

A command opens a short-lived connection and runs three steps. The status is byte 15 of each answer; `00` is success.

| Step | Request (business code) | Answer |
|---|---|---|
| 1. Handshake | `a6` (`0x00a6`), payload = device ID (4 bytes, big-endian) | `a6`, 32-byte nonce at offset 40 |
| 2. Login | `a1` (`0x00a1`), see below | `a1`, status `00` when the credentials are right (`10` on a wrong password) |
| 3. Switch | `0201` (`0x0201`), see below | `0201`, status `00` |

After step 3 the plug broadcasts its new state on UDP by itself, so the integration never reads it over TCP.

### Frame header (40 bytes)

Same shape as a broadcast frame: `fef0`, length, version `0305`, business code, a 4-byte session (zero works on a
direct connection), serial, message type `01`, status, 2 bytes, a 6-byte relation ID, a 4-byte Unix time, 10 bytes,
then the `f0fe` marker. The 4-byte trailer is two CRC-16 (seed `0x1021`): the first over the whole frame, the second
over the first plus 32 zero bytes. The plug only checks the first one.

### Login payload (`a1`)

`resetVersion` (2, little-endian, `12` here) + user ID (4, little-endian) + a 32-byte dynamic code + one `00`. The
dynamic code answers the nonce challenge: its first two bytes are `CRC-16(user_id_le4 + nonce32 + password)`
little-endian, the rest zero.

### Switch payload (`0201`)

Device ID (4, big-endian) + user ID (4, little-endian) + the 32-byte **encrypted password** + `01 02 00 00` + the
state (1 byte: `01` on, `00` off). The password field is the password, zero-padded to 32 bytes, then **AES-192-ECB**
encrypted with the fixed key `OGE201600000000000000000`. Sending the password in clear is what made earlier attempts
fail with status `07`.

Do not try command codes at random on a plug: some may reset it.
