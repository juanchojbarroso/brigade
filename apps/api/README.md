# apps/api

FastAPI backend. Python 3.12, managed with **uv**. Source of truth for the API contract (OpenAPI). Rules: `.claude/rules/api.md`.

Stack: FastAPI · Pydantic · SQLModel · SQLite · pytest · ruff. Planned: OR-Tools (CP-SAT) for scheduling.

## Run

```sh
pnpm api                 # from the repo root (uv installs Python 3.12 and deps on first run)
curl localhost:8000/health   # {"status":"ok"}
```

Interactive docs: http://localhost:8000/docs

## Demo users

With `DEMO_MODE=true`, every start drops and re-seeds the database with two fake restaurants (Mercado Lunch Bar, lunch-heavy; Noche Bistro, dinner-heavy), each with a manager and three workers. Demo tokens change on every start.

With `DEMO_MODE=true`, `GET /demo/users` lists them with their demo token, and `GET /me` with `Authorization: Bearer <token>` says who you are. With it off (the default), `/demo/users` is 404 and every token is rejected with 401.

**Never set `DEMO_MODE=true` on an API that holds real data.** The public demo runs with it on only because its data is fake and rebuilt on every start. `/demo/users` is public and hands out every user's token, managers included, so anyone could act as any restaurant.

There are no migrations: the schema is built by `create_all`. With `DEMO_MODE=true` that happens on every start. A `brigade.db` built without it keeps its old schema (e.g. foreign keys without `ON DELETE CASCADE`, which regenerating a schedule needs): delete the file to rebuild it.

```sh
DEMO_MODE=true pnpm api
TOKEN=$(curl -s localhost:8000/demo/users | jq -r '.data[0].demo_token')
curl -H "Authorization: Bearer $TOKEN" localhost:8000/me
```

The seed also simulates 4 weeks of **visitor events** per restaurant (`app/seed.py`, fixed random seed). `GET /demand` returns the caller's restaurant's **demand** (weighted sum per weekday × hour, Madrid time; weights in `app/domain/demand.py`) with a heatmap level per cell. Managers only: a worker gets 403.

```sh
curl -H "Authorization: Bearer $TOKEN" localhost:8000/demand
```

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
| `app/auth.py`   | `current_user`: demo bearer token → user (role, restaurant); else 401   |
| `app/models.py` | DB tables (`Restaurant`, `User`)                                        |
| `app/seed.py`   | Fake demo data, rebuilt on every start (`pnpm api:seed` by hand)        |
| `app/routes/`   | Thin HTTP routes                                                        |
| `app/services/` | Glue: DB + domain                                                       |
| `app/domain/`   | Pure logic, no DB/FastAPI imports                                       |
| `tests/`        | pytest. `test_route_coverage.py` fails if a non-public route lacks auth |

**Tenant-isolation guard:** every route must depend on `current_user` unless its `(method, path)` is in `PUBLIC_ROUTES` in `tests/test_route_coverage.py`.
