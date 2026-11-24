# FastAPI standard (FA-)

The rules live in `.claude/rules/api.md` (and `shared.md`). This file holds only what they leave out. Read it when reviewing an API change.

## Why the non-obvious rules exist

- FA-DB-01/05 (separate input, output and table models): accepting a table model lets a client set fields it must not (mass assignment), and returning one leaks columns and couples clients to the schema.
- FA-ARQ-07 / FA-SEC-06 (`get_owned_x` dependency): the ownership check is written once, so no route can forget it. A dependency shared by several others runs once per request (FastAPI caches it), so chaining them is free.
- FA-API-14 (`def` for blocking work): an `async def` route runs on the event loop, so blocking work there (sync SQLAlchemy, the CP-SAT solver) freezes every request. A `def` route runs in the thread pool. Work that takes seconds belongs in a queue (202 + job id); not needed yet.
- FA-DB-09 (one business operation = one transaction, committed by the service): a commit halfway leaves half-written data if the next step fails. Regenerating a schedule deletes and inserts in one transaction.
- FA-ERR-01 (domain exceptions in services, one handler): services stay HTTP-agnostic and testable, and every error leaves through the same envelope.

## Review checks (not in the rules)

Structure and Python:

- FA-ARQ-03: one `APIRouter` per resource, with `tags`.
- FA-DEP-01/03: `Annotated[T, Depends(...)]` aliases (`CurrentUser`, `SessionDep`); role checks as dependencies, not `if` in the body.
- FA-PY-11/14: modern types (`list[x]`, `x | None`, `collections.abc`); `Literal` or `StrEnum` for closed values.
- FA-PY-16/17: no `-> Any` on routes; no `assert` as a runtime check.
- FA-PY-18/19: keyword-only (`*`) when a function takes two params of the same type; `@dataclass` for internal structures that never cross the API.
- FA-PY-22: a docstring says what the name does not (who may call it, what is scoped); never restate the name.
- FA-ERR-06: `raise NewError(...) from error` inside `except`.

Data:

- FA-DB-02: constraints (`ge`, `le`, `max_length`) on the schema, not checked by hand.
- FA-DB-04: cascades declared in the ORM and in the DB (`ON DELETE CASCADE`).
- FA-DB-10: PATCH applies `model_dump(exclude_unset=True)`.
- FA-DB-12: SQLAlchemy 2.0 `select()`; when iterating relations, `selectinload`/`joinedload` (no N+1).
- FA-DB-13: a list's `count` is its own query, not `len()` of the page.

HTTP:

- FA-API-06/12: one trailing-slash convention; reads are `GET`.
- FA-API-09: no personal data in the path or query.
- FA-API-13: `/health` is liveness. Add readiness (`SELECT 1` → 200/503) once something routes traffic on it.
- FA-SEC-08: CORS lists exact origins (`CORS_ORIGINS`).
- FA-SEC-09: dev or demo-only endpoints exist only when their flag is on (`DEMO_MODE`).

Config and tests:

- FA-CFG-01/02/03: `pydantic-settings`; secrets as `SecretStr` with no default; refuse to start with placeholder secrets outside local.
- FA-CFG-10: `.env.example` committed, `.env` ignored.
- FA-TST-02/03: `TestClient` on the real app with real (demo) tokens; authentication is never bypassed.
- FA-TST-04/10: factories with overrides; `pytest.mark.parametrize` for equivalent cases.
- FA-TST-05/06: every `{id}` route gets success / 404 / other tenant; security properties get their own tests.
- FA-TST-11: pure domain code (solver, demand, satisfaction) is tested without HTTP or a DB.

Tooling:

- FA-TOOL-04: `uv.lock` committed; CI runs `uv sync --locked`.
- FA-TOOL-09/10: CI with minimal `permissions`; format, lint and tests block the merge.
- FA-TOOL-11: `.python-version` is the only source of the Python version.

## Considered and left out

- Not applicable yet, because there is no real login: Argon2 hashing, constant-time login, anti-enumeration messages, refresh-token rotation, one-time reset tokens, rate limiting (FA-SEC-01…05, 11). They come back with real login (X-SEC-02…04).
- Alembic and migration jobs (FA-DB-14…16): the schema is `create_all` and is reseeded on every demo start. With real data: Alembic, reviewed by hand, expand → migrate → contract for risky changes.
- UUID primary keys and a `/api/v1` prefix (FA-DB-03, FA-API-02, FA-API-11): ids are tenant-scoped and another tenant's id answers 404, and both clients are generated from the same commit.
- Docker, Compose, pre-commit, Sentry, email templates (FA-TOOL-03/06/07/08, FA-SEC-12/13): Render builds natively, CI runs the checks, and nothing is emailed.
- `pool_pre_ping` (FA-DB-08): not needed with SQLite.
