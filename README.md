<p align="center">
  <img src="custom_components/see_time/brand/logo.png" alt="See-Time" width="320">
</p>

# See-Time Home Assistant Integration

[![Stable][release-badge]][release-link]
[![Integration quality][quality-badge]][quality-link]
[![Active installations][active-badge]][active-link]
[![All downloads][all-downloads-badge]][all-downloads-link]
[![Latest downloads][latest-downloads-badge]][latest-downloads-link]

**Languages** : [English](README.md) | [Français](README.fr.md)

<!-- Latest release -->
[release-badge]: https://img.shields.io/github/v/release/ppaglier/see-time-homeassistant?label=release&sort=semver&logo=github
[release-link]: https://github.com/ppaglier/see-time-homeassistant/releases/latest
<!-- Integration quality -->
[quality-badge]: https://img.shields.io/badge/quality-bronze-cd7f32
[quality-link]: https://developers.home-assistant.io/docs/core/integration-quality-scale/#-bronze
<!-- Active installations -->
[active-badge]: https://img.shields.io/badge/dynamic/json?url=https://analytics.home-assistant.io/custom_integrations.json&query=%24.see_time.total&color=brightgreen&label=active%20installations&logo=homeassistant
[active-link]: https://analytics.home-assistant.io/custom_integrations.json
<!-- All downloads -->
[all-downloads-badge]: https://img.shields.io/github/downloads/ppaglier/see-time-homeassistant/total?&color=blue&logo=github
[all-downloads-link]: https://github.com/ppaglier/see-time-homeassistant/releases
<!-- Latest downloads -->
[latest-downloads-badge]: https://img.shields.io/github/downloads/ppaglier/see-time-homeassistant/latest/total?&color=blue&logo=homeassistantcommunitystore
[latest-downloads-link]: https://github.com/ppaglier/see-time-homeassistant/releases/latest
<!-- HACS button -->
[hacs-badge]: https://my.home-assistant.io/badges/hacs_repository.svg
[hacs-link]: https://my.home-assistant.io/redirect/hacs_repository/?owner=ppaglier&repository=see-time-homeassistant&category=integration

## About See-Time

**See-Time** is a Wi-Fi smart plug: it switches a device on or off and measures the power it draws. The plugs run
OGEMRAY firmware and are sold under several brands; they are the same "type 2" devices as some Switcher plugs.

This integration brings that plug into Home Assistant. It is **fully local**: the plug broadcasts its state on your
local network about every 1.5 seconds, and commands are sent straight to the plug over your LAN. **Nothing goes
through the cloud**, and the integration keeps working without an internet connection.

It monitors the plug out of the box, and — once you add the control credentials — it can switch it on and off too.

## Features

- **State**: whether the plug is switched on or off, updated within seconds of the plug changing.
- **Power**: the power drawn by the connected device, in watts, in near real time.
- **Energy**: the energy used by the connected device, in kWh, ready for the Energy dashboard.
- **Power and energy of the plug itself**: what it uses (in W and Wh), estimated from its state.
- **Switch** *(optional)*: turn the plug on or off. Needs the control credentials (see
  [Switching the plug](#switching-the-plug-optional)); without them the integration stays read-only.
- **Local push**: no polling. The plug pushes its state and the entities follow it; the device shows up as `local_push`
  in Home Assistant.
- **Availability**: an unplugged or unreachable plug simply goes silent. After 30 seconds without a frame, the entities
  become `unavailable` rather than showing a stale value, and recover on their own when the plug is back.
- **Network discovery**: the plug is found and added from a list, with no IP address to type in the common case.
- **Several plugs**: each plug is its own device and config entry (with host networking — see
  [Troubleshooting](#troubleshooting)).

## Installation

### Prerequisites

Before installing this integration, you need:

- Home Assistant **2026.12.3** or newer.
- A See-Time plug already set up with its mobile app, powered on and on the **same network** as Home Assistant.
- A **fixed IP address** for the plug: reserve one in your router's DHCP settings. The integration tolerates an IP
  change (see [Reconfiguration](#reconfiguration)), but a fixed address is simpler.

### Installation via HACS (Recommended)

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.][hacs-badge]][hacs-link]

<details>
  <summary>Click to show installation instructions</summary>

  1. Make sure you have [HACS](https://hacs.xyz/) installed in your Home Assistant instance.
  2. In Home Assistant, go to **HACS**.
  3. Click on the **⋮** menu in the top-right corner and select **Custom repositories**.
  4. Add this repository URL: `https://github.com/ppaglier/see-time-homeassistant`.
  5. Set the category to **Integration** and click **Add**.
  6. Search for "See-Time" in HACS and click **Download**.
  7. Restart Home Assistant.
</details>

### Manual Installation

<details>
  <summary>Click to show manual installation instructions</summary>

  1. Download the latest release from the [releases page](https://github.com/ppaglier/see-time-homeassistant/releases).
  2. Extract the `custom_components/see_time` folder from the archive.
  3. Copy the `see_time` folder to your Home Assistant `custom_components` directory:
     - If the `custom_components` directory does not exist, create it in your Home Assistant configuration directory
       (where `configuration.yaml` is located).
     - The final path should be: `<config_dir>/custom_components/see_time/`.
  4. Restart Home Assistant.
</details>

## Configuration

### Adding the integration

<details>
  <summary>Click to show the steps to add a plug</summary>

  1. In Home Assistant, go to **Settings** > **Devices & Services**.
  2. Click on the **+ Add Integration** button.
  3. Search for "See-Time" and select it.
  4. The integration scans the network for a few seconds and lists the plugs it finds. **Select yours** and submit.
  5. The plug is added as a **read-only device** (state and power). To switch it on and off, add the control
     credentials afterwards — see [Switching the plug](#switching-the-plug-optional).

  If your plug is **not listed** (some networks block broadcasts, or the plug was still starting up), tick
  **My plug is not listed** and enter its IPv4 address by hand. Checking the address takes up to 10 seconds.
</details>

The plug is identified by its **MAC address**, so it can only be added once, and its IP address can change later
without breaking the entities.

### Reconfiguration

<details>
  <summary>Click to show how to update the plug's IP address</summary>

  If the plug's IP address changes and you did not reserve a fixed one, update it:

  1. Go to **Settings** > **Devices & Services**.
  2. Find the **See-Time** integration.
  3. Click on the **⋮** menu and select **Reconfigure**.
  4. Enter the new IP address and click **Submit**. The integration checks that the address still belongs to the same
     plug (same MAC address) before saving, and keeps the control credentials.
</details>

### Switching the plug (optional)

<details>
  <summary>Click to show how to enable on/off control</summary>

  Switching the plug needs two values that the plug does **not** broadcast on the network:

  - **User ID**: the hexadecimal identifier the plug is paired with, for example `1a2b3c4d`.
  - **Password**: the device password set when the plug was paired with its mobile app.

  Neither is shown in the mobile app. They can be recovered from a capture of the app's traffic — see
  [docs/credentials.md](docs/credentials.md).

  To add them:

  1. Go to **Settings** > **Devices & Services** > **See-Time** and click **Configure**.
  2. Enter the **User ID** and the **Password** (and, if you like, change the **Log level**).
  3. Submit. Home Assistant logs in to the plug to **verify** the credentials before saving them — this does not change
     the state of the plug. If they are right, the **switch** replaces the **state** sensor: update your
     dashboards and automations if they use it.

  To go back to read-only, open **Configure** again and clear both fields. To change another setting, leave the
  **Password** empty: the saved one is kept.
</details>

> The credentials are stored in Home Assistant's own encrypted config storage, never in the logs, and are only ever
> sent to the plug on your LAN. See [Data privacy](#data-privacy).

### Power of the plug itself

The plug does not report what it draws itself, so the integration uses two values: 0.5 W when it is off (standby) and
0.9 W when it is on. If you measured other values, set them (0 to 10 W) in **Settings** > **Devices & Services** >
**See-Time** > **Configure**. They apply from then on: the energy already counted does not change.

## Entities

The integration creates one device per plug, named after the plug, with the entities below. The
main one, named after the plug, is either the **switch** or the **state**, depending on whether the control credentials
are set: only one of them exists at a time.

<details>
  <summary>State (binary sensor, main entity without credentials)</summary>

  - **Entity ID**: `binary_sensor.<plug_name>` (e.g. `binary_sensor.prise_connecte`)
  - **Type**: Binary sensor
  - **Device class**: Power (shown as `On` / `Off`)
  - **Description**: whether the plug is currently switched on.
  - **Availability**: created **only** when no control credentials are set, as the switch shows the same state;
    `unavailable` until the first frame, and after 30 seconds of silence.
  - **Updates**: pushed, within seconds of the plug changing.
</details>

<details>
  <summary>Power (sensor)</summary>

  - **Entity ID**: `sensor.<plug_name>_power` (e.g. `sensor.prise_connecte_power`)
  - **Type**: Power sensor
  - **Unit**: W (Watts)
  - **Device class**: Power
  - **State class**: Measurement
  - **Description**: the power drawn by the device plugged into the socket, in near real time. It is `0` when nothing is
    connected or the plug is off.
  - **Availability**: `unavailable` until the first frame, and after 30 seconds of silence.
  - **Updates**: pushed, about every 1.5 seconds.
</details>

<details>
  <summary>Energy (sensor)</summary>

  - **Entity ID**: `sensor.<plug_name>_energy` (e.g. `sensor.prise_connecte_energy`)
  - **Unit**: kWh
  - **Device class**: Energy
  - **State class**: Total
  - **Description**: the energy used by the device plugged into the socket, added up from **Power**. The total is kept when
    Home Assistant restarts. Nothing is counted while Home Assistant is stopped or the plug is unavailable.
  - **Availability**: `unavailable` until the first frame, and after 30 seconds of silence.
</details>

<details>
  <summary>Device power (sensor)</summary>

  - **Entity ID**: `sensor.<plug_name>_device_power` (e.g. `sensor.prise_connecte_device_power`)
  - **Unit**: W (Watts)
  - **Device class**: Power
  - **State class**: Measurement
  - **Description**: the power drawn by the plug itself: 0.5 W when it is off, 0.9 W when it is on by default. It is not
    measured, and not included in **Power**. See [Power of the plug itself](#power-of-the-plug-itself).
  - **Availability**: `unavailable` until the first frame, and after 30 seconds of silence.
</details>

<details>
  <summary>Device energy (sensor)</summary>

  - **Entity ID**: `sensor.<plug_name>_device_energy` (e.g. `sensor.prise_connecte_device_energy`)
  - **Unit**: Wh
  - **Device class**: Energy
  - **State class**: Total
  - **Description**: the energy used by the plug itself, added up from **Device power** in the same way as **Energy**.
  - **Availability**: `unavailable` until the first frame, and after 30 seconds of silence.
</details>

<details>
  <summary>Switch (main entity with credentials)</summary>

  - **Entity ID**: `switch.<plug_name>` (e.g. `switch.prise_connecte`)
  - **Type**: Switch
  - **Device class**: Outlet
  - **Name**: the name of the plug itself, as it is the main entity of the device.
  - **Description**: turns the plug on or off. It shows the requested state at once (optimistically), then the next
    broadcast from the plug confirms or corrects it.
  - **Availability**: created **only** when the control credentials are set (see
    [Switching the plug](#switching-the-plug-optional)); `unavailable` until the first frame.
</details>

## Energy dashboard

The **Energy** sensor can be added directly to the Home Assistant **Energy dashboard**:

1. Go to **Settings** > **Dashboards** > **Energy**.
2. Under **Individual devices**, add the plug's **Energy** sensor.

To also track what the plug itself uses, add **Device energy** in the same way.

## Troubleshooting

### No message received from the plug

- Check the plug's IP address in your router, and that the plug is powered on.
- Home Assistant must be on the **same network** as the plug: the plug's broadcasts do not cross routers or VLANs.
- With **Docker**, use `network_mode: host`, or publish the broadcast port with `20003:20003/udp`. With a published
  port (rather than host networking), only **one** plug can be used, because the broadcast arrives as a unicast packet
  to a single socket.

### No switch, or it fails to turn on/off

- The **switch** entity appears only when the user ID and the password are set. Add them with **Configure** (see
  [Switching the plug](#switching-the-plug-optional)).
- *"The plug rejected the user ID or the password"*: the credentials are wrong — re-check them against a fresh capture
  ([docs/credentials.md](docs/credentials.md)).
- *"Could not reach the plug on its control port (TCP 10000)"*: the plug is reachable for broadcasts but not for
  control. With Docker, the control port is **TCP 10000**, in addition to the UDP port; `network_mode: host` covers
  both.

### Viewing logs

To see detailed logs, either set the **Log level** to `debug` in the integration's **Configure** screen, or add this to
your `configuration.yaml`:

```yaml
logger:
  default: info
  logs:
    custom_components.see_time: debug
```

Then go to **Settings** > **System** > **Logs** and filter for `see_time`.

## Data privacy

This integration is **fully local**. It only talks to your plug, on your LAN:

- It listens to the plug's UDP broadcasts (read) and sends commands over TCP (control). **No data is sent to any
  server**, See-Time's or anyone else's, and no internet connection is required.
- The optional control **user ID** and **password** are stored in Home Assistant's encrypted config storage. They are
  never written to the logs, and are only ever sent to the plug itself.
- Captures you make to recover the credentials contain those secrets — keep them on your own machine. See
  [docs/credentials.md](docs/credentials.md).

## Supported devices

See-Time branded Wi-Fi smart plugs running OGEMRAY firmware (the same "type 2" protocol as some Switcher plugs):

- **See-Time smart plug** — broadcasts its state on UDP port 20003 and accepts control commands on TCP port 10000.
  - Provides: the state, and the power and energy sensors out of the box. Once the control credentials are set, a switch
    replaces the state sensor.

The protocol is reverse-engineered from one plug; other OGEMRAY plugs with the same frame format should work. See
[docs/protocol.md](docs/protocol.md) for what is known.

## Removal

To remove the integration:

1. Go to **Settings** > **Devices & Services**.
2. Find the **See-Time** integration.
3. Click on the **⋮** menu and select **Delete**, then confirm.

All entities and the device are removed. To also remove the files, delete the
`custom_components/see_time` folder from your Home Assistant configuration directory and restart.

## Inspirations

This project was inspired by and built upon the work of:

- [aioswitcher from TomerFi](https://github.com/TomerFi/aioswitcher) — the Switcher protocol documentation the plug's frame format is based on.
- [voltalis-homeassistant from ppaglier](https://github.com/ppaglier/voltalis-homeassistant) — the project structure, tooling and documentation conventions.

## Contributing

Contributions are welcome! Please follow the [Contribution guidelines](CONTRIBUTING.md) and the
[developer guide](DEV_GUIDE.md) to open an issue or submit a pull request.

## License

This project is [MIT licensed](LICENSE).
