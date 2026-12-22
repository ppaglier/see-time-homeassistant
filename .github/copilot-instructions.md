# See-Time Light Plug Home Assistant - AI Agent Instructions

## Project Overview

A Home Assistant custom integration that shows the state of a See-Time smart plug. The plug broadcasts its state over
UDP. The integration only listens: it never polls or sends anything.

## Documentation map

- `DEV_GUIDE.md`: setup, commands, where code goes, PR checklist
- `docs/architecture.md`: layers, threading, design choices
- `docs/protocol.md`: frame format, and how sure each field is

## Key Patterns

- `lib/` never imports `homeassistant`. `UdpClient` stays synchronous, on the standard `socket` module: no asyncio.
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

## Testing Strategy

- **Unit**: frame parsing, from frames captured on a real plug
- **Integration**: `UdpClient` with real sockets on the loopback interface
- **E2E**: Home Assistant flows and entities, with `UdpClientStub`
