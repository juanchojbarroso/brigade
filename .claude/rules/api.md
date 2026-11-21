---
paths:
  - "apps/api/**"
---

# API rules (FastAPI, Python 3.12)

No team standard exists for Python yet. These are the language-agnostic rules from the React standard plus Python basics.

## Contract

- Keep the public contract (Pydantic schemas) separate from DB tables. Never return table models directly from an endpoint; use a schema.
- After any contract change: regenerate `packages/api-client` (`pnpm gen:api`) and commit it together.
- Endpoint functions are named as the operation (`get_schedule`, `generate_schedule`). Configure `generate_unique_id_function` so that name becomes the TS client operationId.
- Validate all public input with Pydantic (`Field(ge=…, le=…)`, enums), even if the UI already does [ARC-08].

## Errors

- Raise `HTTPException` with a clear status: 404 missing resource, 422 invalid input. Each status/message means one thing. No stack traces or internal details in responses.
- Unknown or missing data → the most restrictive default (unavailable, not available) [SEC-08].

## Code

- Formatting and lint: `uv run ruff format` + `uv run ruff check --fix`. Must be clean before committing.
- Type hints on every function signature. No business numbers inline: constants at module top in `SCREAMING_SNAKE` with units (`TIME_LIMIT_S`).
- Layers: routes (thin) → services (glue: DB + domain) → pure domain modules. The solver is pure (no DB, no FastAPI imports) so it can be unit-tested.
- Outbound calls (e.g. a future LLM) always have a timeout.

## Tests (pytest)

- `tests/test_<module>.py`. Test names describe behaviour and reason (`test_never_assigns_unavailable_slot`).
- Arrange / Act / Assert separated by blank lines. Solver tests use small hand-built teams, not the seed.
- `uv run pytest -q` must stay green.
