# apps/api

FastAPI backend. Python 3.12, managed with **uv**. Source of truth for the API contract (OpenAPI). Rules: `.claude/rules/api.md`.

Stack: FastAPI · Pydantic · SQLModel · SQLite · pytest · ruff. Planned: OR-Tools (CP-SAT) for scheduling.

## Run

```sh
pnpm api                 # from the repo root (uv installs Python 3.12 and deps on first run)
curl localhost:8000/health   # {"status":"ok"}
```

Interactive docs: http://localhost:8000/docs

Settings come from env vars or `apps/api/.env` (see `.env.example`): `DATABASE_URL` (default SQLite file), `DEMO_MODE` (default `false`), `CORS_ORIGINS` (JSON list).

## Test and lint

```sh
pnpm api:test            # or: cd apps/api && uv run pytest -q
cd apps/api
uv run ruff format .     # format
uv run ruff check --fix .
```

CI (`.github/workflows/api.yml`) runs `ruff format --check`, `ruff check` and `pytest`.

## OpenAPI

```sh
pnpm gen:api             # writes packages/api-client/openapi.json
```

Each `operationId` is the endpoint function name (`get_health`), which becomes the TS client method name.

## Layout

| Path            | What                                                                    |
| --------------- | ----------------------------------------------------------------------- |
| `app/main.py`   | App factory (`create_app`), CORS, routers                               |
| `app/config.py` | Settings (pydantic-settings)                                            |
| `app/db.py`     | SQLModel engine and `get_session` dependency                            |
| `app/auth.py`   | `current_user` dependency (stub: always 401 until auth lands)           |
| `app/routes/`   | Thin HTTP routes                                                        |
| `app/services/` | Glue: DB + domain                                                       |
| `app/domain/`   | Pure logic, no DB/FastAPI imports                                       |
| `tests/`        | pytest. `test_route_coverage.py` fails if a non-public route lacks auth |

**Tenant-isolation guard:** every route must depend on `current_user` unless its path is in `PUBLIC_PATHS` in `tests/test_route_coverage.py`.
