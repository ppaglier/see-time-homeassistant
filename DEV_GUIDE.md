# Developer Guide

This guide provides technical information for developers contributing to the See-Time Home Assistant integration.

## Table of Contents

- [Architecture Overview](#architecture-overview)
- [Setting Up the Development Environment](#setting-up-the-development-environment)
- [Running and Debugging](#running-and-debugging)
- [Key Concepts](#key-concepts)
- [Troubleshooting](#troubleshooting)
- [Before Opening a PR](#before-opening-a-pr)
- [Security & Observability Checklist](#security--observability-checklist)

## Architecture Overview

The integration is a thin Home Assistant layer (`apps/home_assistant/`) on top of a layered library (`lib/`: domain,
application, infrastructure). It is a mix of domain-driven design, hexagonal architecture and clean architecture, with a
CQRS-style application layer, modelled on the
[Voltalis integration](https://github.com/ppaglier/voltalis-homeassistant).

More detail in `docs/`:

- [Architecture](docs/architecture.md): layers, coordinators, entities, threading, design choices.
- [Protocol](docs/protocol.md): the broadcast frame format and the TCP control protocol.
- [Credentials](docs/credentials.md): how to recover the control password and user ID from a capture.

### Where does my code go?

| I am adding… | Put it in |
|---|---|
| A field of the plug state | the domain model `lib/domain/plug_management/plugs/plug_state.py` (and its builder); parse it in `lib/infrastructure/dtos/see_time/plug_frame_payload.py`; document it in `docs/protocol.md` |
| A domain model or rule | `lib/domain/` — a `CustomModel` + its `GenericBuilder`, or a service in the bounded context |
| A use case (action / fetch / derive) | an application handler in `lib/application/plug_management/handlers/` (with a command or query), wired in `lib/see_time_module.py` |
| A transport or external call | an adapter in `lib/infrastructure/providers/` implementing a **port** from `lib/domain/shared/providers/` (plus a `*_stub.py` for tests) |
| An entity | `apps/home_assistant/entities/plug_entities/` (with a base in `base_entities/`) + its platform file + translations (`strings.json`, `translations/en.json`, `translations/fr.json`) |

Entities never call an adapter directly: they go through a handler. `lib/` never imports `homeassistant` (the ruff rule
`TID251` fails the lint otherwise), and every domain model has a builder.

## Setting Up the Development Environment

### 1. Clone and install

```bash
git clone https://github.com/ppaglier/see-time-homeassistant.git
cd see-time-homeassistant
uv sync
```

### 2. Verify the installation

```bash
uv run task lint
uv run task typecheck
uv run task test:all
```

### 3. Start Home Assistant with Docker

```bash
docker compose up
```

This starts Home Assistant on `http://localhost` (port 80, see `compose.yaml`), with the integration mounted read-only
as a custom component (`/config/custom_components/see_time`). The compose file also publishes the plug's state port as
**host UDP 18003 → container 20003** (override with `PLUG_RELAY_HOST_PORT`).

- If port 80 is taken, choose another one: `HA_PORT=8081 docker compose up`.
- **Testing against a real plug on Docker Desktop (macOS/Windows):** the container runs in a NAT'd Linux VM and never
  receives the LAN's UDP broadcasts, so start the relay on the host and leave it running while you configure or use the
  integration:

  ```bash
  uv run task relay
  ```

  It listens on host UDP 20003 and forwards the plug's frames to the published port (`127.0.0.1:18003`). Host UDP 20003
  must be free (that is why the container no longer publishes 20003 directly). Control (on/off) does not need the relay:
  it is an outbound TCP connection to the plug, which Docker Desktop routes to the LAN.
- **On a Linux host**, prefer `network_mode: host`: the container then receives the broadcasts directly, no relay needed.

### 4. IDE setup

**VS Code** (recommended): install the Python, Pylance and MyPy extensions. The project auto-configures from
`pyproject.toml`.

**PyCharm**: open the project folder; PyCharm auto-detects the uv environment (`.venv`). Add a run configuration for
`uv run task ...`.

## Running and Debugging

### Run tests

```bash
# All tests with coverage (HTML report in coverage/)
uv run task test:cov

# A specific category
uv run task test:unit
uv run task test:integration
uv run task test:e2e

# A single test
uv run pytest custom_components/see_time/tests/test_init.py -v

# With print output
uv run pytest custom_components/see_time/tests/test_switch.py -v -s

# Find tests with no unit/integration/e2e marker (must print nothing)
uv run task test:miss
```

### Type checking

```bash
# Check all types
uv run task typecheck

# Check one file
uv run mypy custom_components/see_time/lib/domain/plug_management/plugs/plug_state.py
```

### Linting

```bash
# Check all issues
uv run task lint

# Fix what can be fixed
uv run task lint:fix

# Check one file
uv run ruff check custom_components/see_time/switch.py --fix
```

### Format code

```bash
# Check formatting
uv run task format

# Fix formatting
uv run task format:fix
```

### Docker Compose

```bash
# Start Home Assistant (detached)
docker compose up -d

# Follow the logs
docker compose logs -f see-time-homeassistant

# Stop
docker compose down

# Stop and drop the config volume (fresh Home Assistant)
docker compose down -v
```

### Debug Home Assistant

The integration is mounted read-only in the container. To debug:

1. Follow the container logs: `docker compose logs -f see-time-homeassistant`.
2. Open the UI at `http://localhost`.
3. Add the See-Time integration via **Settings** > **Devices & Services**.
4. Set the log level to `debug` in the integration's **Configure** screen, then read the logs.

Receiving the plug's state from Docker needs the published UDP port (host `18003` → container `20003`); on Docker
Desktop also run the relay (`uv run task relay`, see "Start Home Assistant with Docker"). Control is outbound TCP to the
plug on port `10000` and works without the relay. The end-to-end tests do not need a plug: they swap in the stubs.

## Key Concepts

### Ports and adapters

The library depends on **ports** (abstract interfaces in `lib/domain/shared/providers/`), never on sockets. The
adapters in `lib/infrastructure/providers/` implement them:

- `PlugStateListener` → `PlugStateListenerUdp` (reads the UDP broadcast) and `PlugStateListenerStub` (tests).
- `PlugController` → `PlugControllerTcp` (the TCP control protocol).

A new transport is a new adapter behind the same port; nothing else changes.

### Builders

Every domain model has a `GenericBuilder` (`lib/domain/shared/generic_builder.py`): immutable, with `with_*` methods
returning a copy and a `DEFAULT_VALUES`. Tests read better for it:

```python
state = PlugStateBuilder().with_is_on(True).with_power(920.0).build()
```

### Handlers

A use case is one handler in `lib/application/`, with a single `handle(...)` method. An **action** takes a command and
drives a port:

```python
class SetPlugStateHandler:
    def handle(self, command: SetPlugStateCommand) -> None:
        self.__plug_controller.set_state(device_id=command.device_id, on=command.on)
```

`SeeTimeLightPlugModule.setup_handlers()` creates every handler and exposes it as an attribute. The Home Assistant
module **inherits** that library module, so it builds the adapters and then has every handler ready.

### Coordinators

The integration is **push only**. `PlugStateCoordinator` (in `apps/home_assistant/coordinators/`) runs no polling; a
background thread listens to the plug through the `PlugStateListener` port and hands each `PlugState` to the event loop
with `call_soon_threadsafe`. After `FRAME_TIMEOUT` (30 s) without a frame, it reports an error and the entities become
`unavailable`. The base class is `BaseSeeTimeCoordinator`.

### Entities

`SeeTimeBaseEntity` (`CoordinatorEntity`) is the root; `SeeTimePlugEntity` adds the device. The concrete entities live
in `entities/plug_entities/`. They read from the coordinator, and the switch **writes through `SetPlugStateHandler`** —
never calling an adapter directly — then trusts the next broadcast.

### Tests and markers

Every test carries exactly one marker:

- `unit` — pure logic (parsing, builders, frame construction), no I/O.
- `integration` — the adapters against real loopback sockets (`PlugStateListenerUdp`, `PlugControllerTcp`).
- `e2e` — the full integration inside a Home Assistant test harness, with the port stubs swapped in.

`uv run task test:miss` fails if a test has no marker.

## Troubleshooting

### Lock issues

```bash
# Re-resolve after editing dependencies in pyproject.toml
uv lock
uv sync

# Rebuild a broken environment
rm -rf .venv
uv sync
```

### Type check fails but tests pass

Usually a missing type hint or a wrong import path. Run it with error codes:

```bash
uv run mypy custom_components --show-error-codes
```

### Docker Compose issues

```bash
# Make sure containers are stopped
docker compose down

# Rebuild the image
docker compose build --no-cache

# Start fresh
docker compose up
```

### Home Assistant not loading the integration

1. Check the container logs: `docker compose logs see-time-homeassistant`.
2. Make sure `manifest.json` is valid JSON.
3. Check `config_flow.py` for syntax errors.
4. Restart: `docker compose restart see-time-homeassistant`.

### No frames in the container

The plug's broadcast reaches the container in one of two ways:

- **Linux host:** use `network_mode: host`; the container receives the broadcast directly.
- **Docker Desktop (macOS/Windows):** the container is isolated from the LAN, so run the host relay and keep it running:

  ```bash
  uv run task relay   # or: python tools/udp_relay.py
  ```

  It forwards the plug's frames to the published port (`18003` → container `20003`). Host UDP 20003 must be free. See
  `tools/udp_relay.py` and `compose.yaml`.

  If the relay runs but the plug stays unavailable after `docker compose restart`, Docker Desktop may have stopped
  forwarding the UDP port. Recreate the container (the volumes are kept): `docker compose up -d --force-recreate`.

## Further Reading

- [Domain-Driven Design basics](https://www.domainlanguage.com/ddd/)
- [Home Assistant integration documentation](https://developers.home-assistant.io/docs/creating_integrations_intro/)
- [Pydantic validation](https://docs.pydantic.dev/latest/)
- [Pytest best practices](https://docs.pytest.org/en/stable/goodpractices.html)
- [aioswitcher](https://github.com/TomerFi/aioswitcher) — the related Switcher protocol the frames resemble.

## Before Opening a PR

- [ ] `uv run task lint`, `format`, `typecheck`, `test:miss`, `test:all` and `test:cov:report` (>= 95 %) pass
- [ ] Every new test has one marker: `unit`, `integration` or `e2e`
- [ ] No unique ID changed
- [ ] User-visible change documented in **both** `README.md` and `README.fr.md`
- [ ] `docs/` updated if the architecture or the known frame / control format changed

## Security & Observability Checklist

When adding features, ensure:

### Security

- ✅ The control credentials stay in the Home Assistant config entry (encrypted at rest).
- ✅ No credential, password or user ID is ever logged (even with `%s`).
- ✅ Every frame is validated before use (magic number, length, CRC); a bad frame is dropped, never trusted.
- ✅ Only the plug on the LAN is contacted — no external host, ever.
- ✅ No control command code is tried at random on a plug: some may reset it (see `docs/protocol.md`).

### Observability

- ✅ Errors are logged at the right level; a silent plug is expected, not an error storm.
- ✅ User-facing errors are actionable (config-flow and options errors map to a translated message).
- ✅ No full-frame dumps at `info`; raw bytes stay at `debug`.

### Error handling

- ✅ Use the domain exceptions (`SeeTimeConnectionException`, `SeeTimeAuthenticationException`,
  `SeeTimeControlException`, `SeeTimeValidationException`).
- ✅ A dropped control connection is retried once; a wrong password or a refused command is not.
- ✅ Graceful degradation: the entities become `unavailable`, they never crash the integration.

See the code for live examples:

- Control adapter: [plug_controller_tcp.py](custom_components/see_time/lib/infrastructure/providers/plug_controller_tcp.py)
- Listener adapter: [plug_state_listener_udp.py](custom_components/see_time/lib/infrastructure/providers/plug_state_listener_udp.py)
- Frame validation: [plug_frame_payload.py](custom_components/see_time/lib/infrastructure/dtos/see_time/plug_frame_payload.py)
- Availability: [coordinators/plug_state.py](custom_components/see_time/apps/home_assistant/coordinators/plug_state.py)
