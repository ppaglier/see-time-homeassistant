# Developer Guide

## Architecture

- [Architecture](docs/architecture.md): layers, threading, design choices
- [Protocol](docs/protocol.md): frame format

### Where does my code go?

| I am adding… | Put it in |
|---|---|
| A field of the plug state | the domain model `lib/domain/plug_management/plugs/plug_state.py` (and its builder); parse it in `lib/infrastructure/dtos/see_time/plug_frame_payload.py`; document it in `docs/protocol.md` |
| A domain model or rule | `lib/domain/` — a `CustomModel` + its `GenericBuilder`, or a service in the bounded context |
| A use case (action / fetch / derive) | an application handler in `lib/application/plug_management/handlers/` (with a command or query), wired in `lib/see_time_light_plug_module.py` |
| A transport or external call | an adapter in `lib/infrastructure/providers/` implementing a **port** from `lib/domain/shared/providers/` (plus a `*_stub.py` for tests) |
| An entity | `apps/home_assistant/entities/plug_entities/` (with a base in `base_entities/`) + its platform file + translations (`strings.json`, `translations/en.json`, `translations/fr.json`) |

## Setup

```bash
git clone https://github.com/ppaglier/see-time-homeassistant.git
cd see-time-homeassistant
uv sync
```

Check the installation:

```bash
uv run task lint
uv run task typecheck
uv run task test:all
```

## Start Home Assistant with Docker

```bash
docker compose up
```

Home Assistant runs on `http://localhost` (port 80), with the integration mounted read-only. The compose file also publishes UDP port 20003: without it, the container never receives the frames.

UDP port 20003 must be free (nothing else bound to it). If port 80 is taken, choose another one: `HA_PORT=8081 docker compose up`.

## Run one test

```bash
uv run pytest custom_components/see_time_light_plug/tests/test_init.py -v
```

## Dependencies

After editing `pyproject.toml`:

```bash
uv lock
uv sync
```

## Before Opening a PR

- [ ] `uv run task lint`, `format`, `typecheck`, `test:miss`, `test:all` and `test:cov:report` (>= 95 %) pass
- [ ] Every new test has one marker: `unit`, `integration` or `e2e`
- [ ] No unique ID changed
- [ ] User-visible change documented in **both** `README.md` and `README.fr.md`
- [ ] `docs/` updated if the architecture or the known frame format changed
