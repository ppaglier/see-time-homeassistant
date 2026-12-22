# Developer Guide

## Architecture

- [Architecture](docs/architecture.md): layers, threading, design choices
- [Protocol](docs/protocol.md): frame format

### Where does my code go?

| I am adding… | Put it in |
|---|---|
| A field of the frame | `lib/domain/models.py`, and `docs/protocol.md` |
| Network code | `lib/infrastructure/providers/udp_client.py` |
| An entity | `apps/home_assistant/entities/` + its platform file + translations (`strings.json`, `translations/en.json`, `translations/fr.json`) |

## Setup

```bash
git clone https://github.com/ppaglier/see-time-light-plug-homeassistant.git
cd see-time-light-plug-homeassistant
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

UDP port 20003 must be free: stop `test.py` first. If port 80 is taken, choose another one: `HA_PORT=8081 docker compose up`.

## See the raw frames

```bash
uv run python test.py
```

It prints each frame received and the bytes that changed since the previous one. Use it to identify unknown fields. On macOS, it cannot run while the container is started: they use the same port.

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
