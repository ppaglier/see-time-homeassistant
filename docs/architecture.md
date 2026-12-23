# Architecture

The integration follows the same layering as the
[Voltalis integration](https://github.com/ppaglier/voltalis-homeassistant): a mix of **domain-driven design**,
**hexagonal architecture** and **clean architecture**, with a CQRS-style application layer. It has two parts:

- **`lib/`**: the business library. It knows the plug, its frames and its control protocol, and never imports
  `homeassistant` (ruff rule `TID251`). It can be tested without starting Home Assistant.
- **`apps/home_assistant/`** and the platform files: a thin layer that wires the library into Home Assistant.

```mermaid
flowchart LR
    ENT["Entities"] -- read --> COORD["Coordinator"]
    ENT -- "turn on / off" --> APP
    COORD --> APP["lib/application<br/>handlers"]
    APP --> DOM["lib/domain<br/>models · services · ports"]
    INFRA["lib/infrastructure<br/>UDP listener · TCP controller · payload DTOs"] -. implements .-> DOM
    INFRA -- "UDP broadcast (read)" --- PLUG[("Plug")]
    INFRA -- "TCP command (control)" --- PLUG
```

Reading and control are separate: the plug is read only from its UDP broadcast, and switched only over TCP. The
switch still reads its state from the broadcast, so the two paths never disagree.

## Directory map

```
custom_components/see_time/
├── __init__.py, config_flow.py, const.py
├── binary_sensor.py, sensor.py, switch.py        # platforms: create the entities
├── apps/home_assistant/
│   ├── home_assistant_module.py                  # composition root: builds everything, setup / unload
│   ├── coordinators/                             # base + the push coordinator
│   └── entities/
│       ├── base_entities/                        # the entity inheritance hierarchy
│       └── plug_entities/                        # the concrete entities
└── lib/
    ├── see_time_module.py             # creates every handler (setup_handlers)
    ├── domain/                                   # models, enums, builders, exceptions, ports
    ├── application/                              # one handler per use case (+ commands, queries, DTOs)
    └── infrastructure/                           # UDP listener, TCP controller, payload DTOs, stubs
```

`domain/` and `application/` are split by business area (a *bounded context*). This integration has one:
`plug_management`. Code shared across contexts lives in `domain/shared/`. Tests sit next to the code they cover, in a
`tests/` folder; Home Assistant end-to-end tests are in `custom_components/see_time/tests/`.

## The library (`lib/`)

### Domain — `lib/domain/`

The domain holds the business models and the rules, with no knowledge of Home Assistant, of sockets or of the wire
format.

- **`shared/custom_model.py`** — `CustomModel`, the Pydantic `BaseModel` every model extends (shared config:
  `from_attributes`, `str_strip_whitespace`, …).
- **`shared/exceptions.py`** — the exception hierarchy, rooted at `SeeTimeException`:
  `SeeTimeConnectionException` (transient transport error, retried), `SeeTimeAuthenticationException` (wrong
  credentials, not retried), `SeeTimeControlException` (the plug refused a command) and
  `SeeTimeValidationException` (a received frame failed to parse or validate).
- **`shared/generic_builder.py`** — `GenericBuilder[T]`, the base class of every builder. A builder is immutable
  (`with_*` methods return a copy) and has `DEFAULT_VALUES`, so a test writes `PlugStateBuilder().with_is_on(True).build()`.
- **`shared/providers/`** — the **ports** (hexagonal "driven" interfaces), as `ABC` classes:
  - `PlugStateListener`: discover the plugs on the network, and stream their broadcast state;
  - `PlugController`: log in to a plug and set its state, or just verify credentials.
- **`plug_management/plugs/`** — the `PlugState` model (`device_id`, `device_name`, `hostname`, `ip_address`,
  `mac_address`, `is_on`, `power`) and its `PlugStateBuilder`. `EnergyMeter` turns power
  readings into energy (left Riemann sum).

Every model has a builder; the domain never imports anything from `application/` or `infrastructure/`.

### Application — `lib/application/`

One **handler** per use case, each with a single `handle(...)` method. As in Voltalis, handlers come in three kinds:

- *fetchers / listeners* used by the coordinator to get data from a port;
- *derivers* that turn cached data into Home Assistant concepts with no I/O;
- *actions* called by entities, which take a **command** and drive a port or a domain service.

A **command** (write intent) and a **query** (read intent) are small `CustomModel` objects in `commands/` and
`queries/`. `dtos/` holds the application DTOs returned to the Home Assistant layer. For `plug_management`:

- `SetPlugStateCommand` → `SetPlugStateHandler` (action): switches the plug through `PlugController`;
- `VerifyCredentialsCommand` → `VerifyCredentialsHandler` (action): checks credentials without changing the state.

`SeeTimeLightPlugModule.setup_handlers()` creates every handler and exposes it as an attribute.

### Infrastructure — `lib/infrastructure/`

The **adapters** (hexagonal "driven" implementations) and the wire format.

- **`dtos/see_time/plug_frame_payload.py`** — parses and validates the raw broadcast bytes (magic number, length,
  double CRC-16, field offsets) and maps them to a domain `PlugState`. Validation errors raise a `SeeTime*Exception`.
- **`providers/plug_state_listener_udp.py`** — implements `PlugStateListener` with the standard `socket` module:
  `discover()` lists the plugs for the config flow, and a background loop streams their frames.
- **`providers/plug_controller_tcp.py`** — implements `PlugController`: the TCP control protocol (handshake, login with
  the dynamic code, AES-192 encrypted password, one connection per command, a single retry on a dropped connection).
- **`providers/*_stub.py`** — in-memory test doubles of the ports, used by the end-to-end tests.

### The module

`SeeTimeLightPlugModule` (in `lib/see_time_module.py`) is the library's composition root. Its constructor
takes the logger and the ports (a `PlugStateListener`, and an optional `PlugController`), and `setup_handlers()`
builds the handlers — the control handlers only when a `PlugController` was given. **The Home Assistant
module inherits it** (`SeeTimeLightPlugHomeAssistantModule(SeeTimeLightPlugModule)`), so the Home Assistant layer builds
the real adapters, calls `super().__init__(...)`, and then has every handler ready.

`lib/` never imports Home Assistant: the ruff rule `TID251` (`pyproject.toml`) forbids any `homeassistant` or
`custom_components.see_time.const` import there.

## The Home Assistant layer (`apps/home_assistant/`)

### Setup and unload

`SeeTimeLightPlugHomeAssistantModule.async_setup_entry` builds the adapters (`PlugStateListenerUdp`,
`PlugControllerTcp` when the entry has credentials), calls `super().__init__(...)` and `setup_handlers()`, stores the
module in `entry.runtime_data`, starts the coordinator, and forwards the platforms. Unload stops the listener thread and
frees the UDP port. The module also listens to `EVENT_HOMEASSISTANT_STOP`, as Home Assistant does not unload entries
when it stops.

### Coordinators

They extend `BaseSeeTimeCoordinator`. The integration is **push only**: `PlugStateCoordinator` runs no polling; a
background thread listens to the plug's broadcast through the `PlugStateListener` port and hands each `PlugState` to the
event loop with `call_soon_threadsafe`. After `FRAME_TIMEOUT` without a frame, the entities become unavailable.

### Entities

`SeeTimeBaseEntity` (`CoordinatorEntity`) is the root; `SeeTimePlugEntity` adds the single Home Assistant device (named
after the plug, identified by its MAC address). The concrete entities live in `entities/plug_entities/`:

- `PlugStateBinarySensor`, `PlugPowerSensor` and `PlugDevicePowerSensor` read from the coordinator;
- `PlugEnergySensor` and `PlugDeviceEnergySensor` extend `SeeTimeEnergyEntity`, which feeds an `EnergyMeter` at each
  frame, pauses it when the plug is silent, and restores the total after a restart;
- `PlugStateBinarySensor` (no credentials) and `PlugSwitch` (credentials) are the main entity of the device: no name of
  their own, and never both, as they show the same state. Each platform removes the one that no longer applies;
- `PlugSwitch` reads its state from the coordinator and **writes through `SetPlugStateHandler`** — it never calls an
  adapter directly — then trusts the next broadcast.

### Config and options flow

`config_flow.py` discovers the plugs with `PlugStateListener.discover` and lists them to pick from (manual IP entry is
the fallback). A plug is added read-only; the optional control credentials (password + user ID) are entered in the
**options**, verified with `VerifyCredentialsHandler`, and enable the switch.

## Design choices

- **Push only.** The coordinator has no `update_interval`; it only returns the last frame.
- **Synchronous library.** The adapters use the standard `socket` module. The Home Assistant layer runs them in an
  executor thread, kept for as long as the entry is loaded.
- **Thread safety.** The listener calls back from its thread. The coordinator moves to the event loop with
  `call_soon_threadsafe` before it touches Home Assistant.
- **Frames are matched with the IP address they contain**, not with the source address of the packet. Docker Desktop
  rewrites the source address, so filtering on it rejects every frame.
- **Availability.** An unplugged device just goes silent. After `FRAME_TIMEOUT` without a frame, the coordinator reports
  an error and the entities become unavailable.
- **Unique IDs use the MAC address**, so the IP address can change.
- **Discovery.** The config flow listens on the broadcast port for a few seconds (`PlugStateListener.discover`) and
  lists the plugs it finds, keyed by MAC address, so the user picks one instead of typing an IP. A manual step is the
  fallback.
- **Control is optional.** A plug is added as a read-only device, and its `device_id` is stored so the credentials can
  be verified later. The password and user ID are entered in the **options**: both are verified with a login, which does
  not change the state of the plug, and the switch is added only once they are set.
- **One connection per command.** The plug accepts one control connection at a time, so the platform sets
  `PARALLEL_UPDATES = 1` and each command opens, logs in, switches and closes. A connection dropped right after a
  previous one closed is retried once; a wrong password or a refused command is not.
- **The switch reacts at once but trusts the broadcast.** It shows the requested state optimistically, then the next
  broadcast (about 1.5 s later) confirms or corrects it.
- **Clean stop.** The listener ends its thread within one second. The coordinator waits for it on unload, so a reload
  finds the port free.

## Several plugs

Each entry binds its own socket on the same port with `SO_REUSEADDR`. Linux delivers a **broadcast** to all of them, so
several plugs work with host networking. With a published Docker port, packets arrive as unicast and only one socket
gets them: only one plug works.

## Why it is built this way

- **Separate library.** The plug's rules — the frame format, the double CRC, the AES-192 control login — are the
  complicated part. In the library they get fast unit tests, and the reverse-engineered protocol stays behind two ports
  (`PlugStateListener`, `PlugController`).
- **Ports and adapters.** The Home Assistant layer, the tests and any future transport depend on the interfaces in
  `domain/shared/providers/`, not on the sockets. The end-to-end tests swap in the stubs.
- **CQRS-style handlers.** Each use case is one small, testable handler, so the Home Assistant entities and coordinator
  stay thin.
