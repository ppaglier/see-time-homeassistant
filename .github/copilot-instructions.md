# See-Time Home Assistant - AI Agent Instructions

## Project Overview

A Home Assistant custom integration that shows the state of a See-Time smart plug. The plug broadcasts its state over
UDP. The integration only listens: it never polls or sends anything.

## Documentation map

- `DEV_GUIDE.md`: setup, commands, where code goes, PR checklist
- `CONTRIBUTING.md`: code style, tests, commits, **release workflow**
- `docs/architecture.md`: patterns behind the code, layers, threading, design choices
- `docs/protocol.md`: frame format, and how sure each field is
- `docs/credentials.md`: how a user recovers the control password and user ID

## Architecture (DDD / hexagonal / clean, CQRS-style)

Same layering as the Voltalis integration. See `docs/architecture.md` for the full description.

### Home Assistant layer — `apps/home_assistant/` + platform files

- **Entry point**: `__init__.py`; **config/options flow**: `config_flow.py`; **platforms**: binary_sensor, sensor, switch.
- **Composition root**: `apps/home_assistant/home_assistant_module.py` builds the adapters and **inherits** the lib module `SeeTimeLightPlugModule`.
- **Coordinators**: `apps/home_assistant/coordinators/` (a `BaseSeeTimeCoordinator` and the push coordinator).
- **Entities**: `apps/home_assistant/entities/base_entities/` (inheritance hierarchy) and `plug_entities/` (concrete). Entities read from the coordinator and write **through a handler**, never calling an adapter directly.

### Library layer — `lib/` (never imports `homeassistant`)

- **Domain** (`lib/domain/`): models (`CustomModel`), enums, **builders** (`GenericBuilder`), exceptions (`SeeTimeException` and friends) and **ports** (ABCs in `domain/shared/providers/`: `PlugStateListener`, `PlugController`). Split by bounded context (`plug_management`); cross-context code in `domain/shared/`.
- **Application** (`lib/application/`): one `*Handler` per use case with a `handle(...)` method, plus `commands/`, `queries/` and `dtos/`. `SeeTimeLightPlugModule.setup_handlers()` creates them all.
- **Infrastructure** (`lib/infrastructure/`): adapters implementing the ports (`plug_state_listener_udp.py`, `plug_controller_tcp.py`, `*_stub.py`) and the wire-format DTOs that parse raw bytes (`dtos/see_time/`).

## Key Patterns

- `lib/` never imports `homeassistant` (ruff `TID251`). The adapters stay synchronous, on the standard `socket` module: no asyncio.
- Respect the layers: domain knows nothing of application/infrastructure; the Home Assistant layer depends on the **ports**, not the adapters. Add a use case as an application handler, not as logic in an entity or coordinator.
- Every domain model has a builder; parsing of raw bytes belongs in an infrastructure DTO, not in the domain model.
- Home Assistant objects are only touched from the event loop. From the listening thread, use `call_soon_threadsafe`.
- Never filter on the source address of a packet: Docker rewrites it. Use the address inside the frame.
- Never send guessed command codes to a real plug: see "Control" in `docs/protocol.md`.
- Do not add an `update_interval`: the integration is push only.
- Do not expose a frame field marked as not verified in `docs/protocol.md`.
- Use `probatio` for schemas: Home Assistant ships it and aliases `voluptuous` to it.
- Use type hints everywhere. Mypy is strict in this repo.
- Keep line length <= 120.

## Commands (uv + Taskipy)

```bash
uv sync                       # Install dependencies
uv run task lint              # Lint checks
uv run task format            # Format checks
uv run task typecheck         # Type checks
uv run task test:unit         # Unit tests
uv run task test:integration  # Integration tests
uv run task test:e2e          # End-to-end tests
uv run task test:cov          # Test coverage
docker compose up             # Start Home Assistant
```

## Critical Conventions

1. **User docs focus** - README.md and README.fr.md are for Home Assistant users only. Update both.
2. **Tech docs separation** - Developer guidance goes in `DEV_GUIDE.md`, `CONTRIBUTING.md` and `docs/`.
3. **Tests markers** - Every test has one marker: `unit`, `integration` or `e2e`.
4. **Translations** - `strings.json` and `translations/en.json` are identical. Update `translations/fr.json` with them.
5. **Branching (mandatory)** - `main` is for releases only, `dev` for pre-releases (`-rc.N`) only. Never commit or push
   directly to either: branch from `dev` and open a PR into `dev`. `main` only receives PRs from `dev`.
6. **Version bump** - Every PR bumps the version in `manifest.json` and `pyproject.toml`. Run `uv lock` afterwards.

## Releases

- Follow the [release workflow](../CONTRIBUTING.md#release-workflow) step by step, and write the notes from the
  [release template](release_template.md). Read both before acting: do not infer the process from previous releases.
- Merge, publish or bypass a branch rule only when a maintainer asks for it.
- If the documentation does not match what GitHub requires, say so and fix the documentation.

## Testing Strategy

- **Unit**: frame parsing, from frames captured on a real plug
- **Integration**: `UdpClient` with real sockets on the loopback interface
- **E2E**: Home Assistant flows and entities, with `UdpClientStub`
