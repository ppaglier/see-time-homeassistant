# See-Time Home Assistant Integration

[![Stable][release-badge]][release-link]

**Languages** : [English](README.md) | [Français](README.fr.md)

[release-badge]: https://img.shields.io/github/v/release/ppaglier/see-time-homeassistant?label=release&sort=semver&logo=github
[release-link]: https://github.com/ppaglier/see-time-homeassistant/releases/latest
[hacs-badge]: https://my.home-assistant.io/badges/hacs_repository.svg
[hacs-link]: https://my.home-assistant.io/redirect/hacs_repository/?owner=ppaglier&repository=see-time-homeassistant&category=integration

## About

This integration shows the state of a See-Time smart plug in Home Assistant, and can switch it on or off. It is fully local: the plug broadcasts its state on your network about every 1.5 seconds, and commands are sent straight to the plug. Nothing goes through the cloud.

## Features

- **State**: whether the plug is switched on or off, updated within seconds
- **Power**: the power drawn by the connected device, in watts
- **Switch**: turn the plug on or off (optional, needs the credentials below)
- **Availability**: the entities become unavailable when the plug has been silent for 30 seconds

Switching is **optional**: leave the credentials empty and the integration stays read-only (state and power only).

## Installation

### Prerequisites

- Home Assistant 2026.12.3 or newer
- A plug already set up with its mobile app, on the same network as Home Assistant
- A fixed IP address for the plug: reserve one in the DHCP settings of your router

### Installation via HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.][hacs-badge]][hacs-link]

1. In **HACS**, open the **⋮** menu and select **Custom repositories**
2. Add `https://github.com/ppaglier/see-time-homeassistant` with the category **Integration**
3. Search for "See-Time" and click **Download**
4. Restart Home Assistant

### Manual Installation

1. Download the latest release from the [releases page](https://github.com/ppaglier/see-time-homeassistant/releases)
2. Copy its content to `<config_dir>/custom_components/see_time_light_plug/`
3. Restart Home Assistant

## Configuration

1. Go to **Settings** > **Devices & Services** > **+ Add Integration**
2. Search for "See-Time"
3. The integration scans the network and lists the plugs it finds. **Select yours** and submit — it is added as a read-only device. If it is not listed, tick **My plug is not listed** to type its IP address instead.

That is all that is needed to read the plug's state. To switch it on and off, add the control credentials afterwards (see below).

If the IP address of the plug changes, open the **⋮** menu of the integration and select **Reconfigure** to update it.

### Switch the plug on and off (optional)

Switching the plug needs two values that the plug does not broadcast. Add them with the integration's **Configure** button (**Settings** > **Devices & Services** > **See-Time** > **Configure**):

- **Password**: the device password set when the plug was paired.
- **User ID**: the hexadecimal identifier the plug is paired with, for example `1a2b3c4d`.

They are not shown in the mobile app; they can be read from a capture of the app's traffic (see [docs/protocol.md](docs/protocol.md)). When you enter them, Home Assistant checks them against the plug before saving, and the switch entity appears. Clear both to go back to read-only.

## Entities

| Entity | Type | Description |
|---|---|---|
| State | Binary sensor | `On` when the plug is switched on, `Off` otherwise |
| Power | Sensor (W) | Power drawn by the connected device |
| Plug | Switch | Turns the plug on or off. Added only when the credentials are set |

## Troubleshooting

**"No message received from the plug"**

- Check the IP address of the plug in your router.
- Home Assistant must be on the same network as the plug: broadcasts do not cross routers or VLANs.
- With Docker, use `network_mode: host`, or publish the port with `20003:20003/udp`. With a published port, only one plug can be used.

**No switch, or it fails to turn on/off**

- The switch appears only when the password and the user ID are set. Add them with **Configure**.
- "The plug rejected the password or the user ID": the credentials are wrong; check them.
- With Docker, the control port is TCP 10000, in addition to the UDP port. `network_mode: host` covers both.

**More logs**: click **Configure** on the integration and set the log level to `debug`.

## Removal

Go to **Settings** > **Devices & Services**, open the integration, then select **Delete** in the **⋮** menu.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and the [developer guide](DEV_GUIDE.md).

## License

[MIT](LICENSE)
