---
paths:
  - "apps/api/**"
---

# API rules (FastAPI, Python 3.12)

Shared rules apply first; this file only adds stack-specific rules.

Rule IDs in brackets. Reasons, review-only checks and what was left out: `docs/standards/fastapi.md`.

## Python 3.12

- The source standard targets 3.14. Write 3.12 syntax: `except (A, B):` (never `except A, B:`), quoted forward refs (`list["Item"]`), `Generator[T, None, None]`.

## Contract

- Keep the public contract (Pydantic schemas) separate from DB tables. Never return table models directly from an endpoint; use a schema [FA-DB-01, FA-DB-05].
- Endpoint functions are named as the operation (`get_schedule`, `generate_schedule`); implements X-API-03 via `generate_unique_id_function` returning that name.
- Validate all public input with Pydantic (`Field(ge=…, le=…)`, enums), even if the UI already does [FA-DB-02].

## Tenant isolation (hard requirement) [X-TEN]

- Implements X-TEN-01: the tenant is the caller's restaurant, resolved by the shared `current_user` dependency (demo token in the MVP) [FA-DB-11]. Never accept `restaurant_id` from the path, query or body; request schemas use `extra="forbid"`.
- Every DB query on tenant data filters by `current_user.restaurant_id`, and aggregates filter before aggregating.
- Implements X-TEN-02 via a `get_owned_x` dependency: load by id scoped to `current_user.restaurant_id`, raise not-found otherwise [FA-ARQ-07, FA-SEC-06]. No unscoped `session.get(Model, id)` in routes.
- Another tenant's resource → 404 (not 403, so ids don't leak). Wrong role → 403.
- Implements X-TEN-03: every endpoint with tenant data ships with a cross-tenant test. The route-coverage test (every non-allowlisted route depends on `current_user`) must stay green; adding to the public allowlist needs a reason in the PR.
- `/demo/users` and demo-token resolution only work with `DEMO_MODE=true` (default off, fail closed: 404 / 401). Never enable it by default in code or config committed for non-demo environments.
- Full checklist: `docs/product.md` → "Tenant isolation checklist".

## Errors

- Implements X-ERR-01 via domain exceptions raised in services and one `exception_handler` that renders the envelope; override the 422 handler too [FA-ERR-01, FA-ERR-02, FA-ERR-04].
- No stack traces or internal details in responses [FA-ERR-05].
- Implements X-SEC-05: unknown or missing data → the most restrictive default (unavailable, not available).

## Code

- Formatting and lint: `uv run ruff format` + `uv run ruff check --fix`. Must be clean before committing.
- Type hints on every function signature. No business numbers inline: constants at module top in `SCREAMING_SNAKE` with units (`TIME_LIMIT_SECONDS`) [X-CFG-03].
- Layers: routes (thin) → services (glue: DB + domain) → pure domain modules. The solver is pure (no DB, no FastAPI imports) so it can be unit-tested.
- Routes never query the database: no `select(...)` or `session.exec(...)` in `app/routes/`. They call a service function (scoped by `restaurant_id`) and map its result to a schema. Reuse an existing service query (e.g. `shifts_for_restaurant`) instead of writing a copy. Pinned by `tests/test_layers.py`.
- The solver is CPU-bound: call it from `def`, not `async def` [FA-API-14].
- Outbound calls (e.g. a future LLM) always have a timeout.

## Tests (pytest)

- `tests/test_<module>.py`. Test names describe behaviour and reason (`test_never_assigns_unavailable_slot`).
- Implements X-TST-04 (Arrange / Act / Assert; the `pytest.raises` case is in the shared rule). Solver tests use small hand-built teams, not the seed.
- Implements X-TST-03 via a SQLite database per test and `dependency_overrides` on `get_db` [FA-TST-01, FA-TST-09].
- `uv run pytest -q` must stay green.
