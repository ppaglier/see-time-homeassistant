# Architecture

The integration has two parts:

- **`lib/`**: the UDP client and the frame parser. It never imports `homeassistant` (ruff rule `TID251`).
- **`apps/home_assistant/`** and the platform files: a thin layer that wires the library into Home Assistant.

```mermaid
flowchart LR
    PLUG["Plug"] -- "UDP broadcast" --> CLIENT["UdpClient<br/>(executor thread)"]
    CLIENT -- "SmartPlugFrame" --> COORD["Data coordinator<br/>(event loop)"]
    COORD --> ENT["Binary sensor<br/>Power sensor<br/>Switch"]
    ENT -- "turn on / off" --> CTRL["TcpControlClient<br/>(executor thread)"]
    CTRL -- "TCP command" --> PLUG
```

Reading and control are separate: the plug is read only from its UDP broadcast, and switched only over TCP. The
switch still reads its state from the broadcast, so the two paths never disagree.

## Directory map

```
custom_components/see_time_light_plug/
├── __init__.py, config_flow.py, const.py
├── binary_sensor.py, sensor.py, switch.py   # platforms: create the entities
├── apps/home_assistant/
│   ├── see_time_light_plug_module.py   # builds everything, setup / unload
│   ├── coordinators/                   # receives the frames
│   └── entities/
└── lib/
    ├── domain/models.py                # SmartPlugFrame: parsing and validation
    └── infrastructure/providers/       # UdpClient (read), TcpControlClient (switch)
```

Tests sit next to the code they cover, in a `tests/` folder. Home Assistant end-to-end tests are in `custom_components/see_time_light_plug/tests/`.

## Design choices

- **Push only.** The coordinator has no `update_interval`. `_async_update_data` only returns the last frame.
- **Synchronous client.** `UdpClient` uses the standard `socket` module. The Home Assistant layer runs it in an executor thread, which it keeps for as long as the entry is loaded.
- **Thread safety.** `UdpClient` calls back from its thread. The coordinator moves to the event loop with `call_soon_threadsafe` before it touches Home Assistant.
- **Frames are matched with the IP address they contain**, not with the source address of the packet. Docker Desktop rewrites the source address, so filtering on it rejects every frame.
- **Availability.** An unplugged device just goes silent. After `FRAME_TIMEOUT` without a frame, the coordinator reports an error and the entities become unavailable.
- **Unique IDs use the MAC address**, so the IP address can change.
- **Discovery.** The config flow listens on the broadcast port for a few seconds (`UdpClient.discover`) and lists the
  plugs it finds, keyed by MAC address, so the user picks one instead of typing an IP. A manual step is the fallback.
- **Control is optional.** A plug is added as a read-only device, and its `device_id` is stored so the credentials can
  be verified later. The password and user ID are entered in the **options** (not the add flow): both are verified with
  a login, which does not change the state of the plug, and the switch is added only once they are set. `TcpControlClient`
  stays synchronous, like `UdpClient`, and runs in an executor thread.
- **One connection per command.** The plug accepts one control connection at a time, so the platform sets
  `PARALLEL_UPDATES = 1` and each command opens, logs in, switches and closes. A connection dropped right after a
  previous one closed is retried once; a wrong password or a refused command is not.
- **The switch reacts at once but trusts the broadcast.** It shows the requested state optimistically, then the next
  broadcast (about 1.5 s later) confirms or corrects it.
- **Clean stop.** `close()` ends the thread within one second. The coordinator waits for it on unload, so a reload finds the port free. Home Assistant does not unload entries when it stops: the module listens to `EVENT_HOMEASSISTANT_STOP`.

## Several plugs

Each entry binds its own socket on the same port with `SO_REUSEADDR`. Linux delivers a **broadcast** to all of them, so several plugs work with host networking. With a published Docker port, packets arrive as unicast and only one socket gets them: only one plug works.
