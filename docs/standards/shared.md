# Brigade code standards

Distilled from the maintainer's private code-standards vault (reverse-engineered from `fastapi/full-stack-fastapi-template` and a Next.js 16 reference app), keeping only what applies to Brigade. Last distilled 2026-11-24.

## How the standards are layered

Each fact lives in one place, so an agent loads only what the task needs:

1. `AGENTS.md`: always loaded. Workflow, layout, definition of done.
2. `.claude/rules/*.md`: loaded by path. The rules themselves, one line each, with IDs. **Canonical.**
3. `docs/standards/*.md` (this folder): read on demand, for reviews or when changing a rule. Only what the rules leave out: the reason behind non-obvious rules, review-only checks, and what was considered and left out.
   - `shared.md` (this file): ID scheme, notes on shared rules, known gaps.
   - `fastapi.md`: API (`FA-`).
   - `react.md`: web and mobile (`RX-`; mobile follows it too).

IDs: `X-` shared · `FA-` FastAPI · `RX-` React (web and mobile) · `MB-` mobile-only (none yet). `FA-`/`RX-` keep the vault's original ID after the prefix, because source IDs collide (`ERR-01` means different things in each). When a concept is the same in every stack, the `X-` rule is the entry and the stack rule says "implements X-… via …". Code comments cite IDs, so never renumber.

## Why the shared rules exist

- X-API (contract-first): two clients and one API drift apart quickly. Generating the client from OpenAPI turns a contract break into a type error in the same PR, not a runtime bug on a phone.
- X-ERR (one envelope, closed codes): clients branch on `code`, never on text. A missing `Record<ErrorCode, …>` entry fails the build, so a new API code cannot ship without user copy.
- X-HTTP-01: 401 makes a client re-authenticate and 403 does not; 404 for another tenant's id avoids confirming that it exists.
- X-TEN: broken object-level authorization (BOLA/IDOR) is #1 in the OWASP API Top 10 and no linter catches it. Only a scoped query on every access, plus a test per endpoint, does.
- X-CFG-01 (fail fast): a bad config should stop a deploy, not surface at 3 a.m.
- X-SEC-05 (most restrictive default): an unknown availability is "unavailable"; an unknown role gets nothing.
- X-TST-03 (real DB per test): ORM mocks give false confidence, and shared data makes tests flaky.

## Notes

- **SQLite and X-DATE-02.** SQLite has no timezone-aware datetime: `DateTime(timezone=True)` stores and returns naive values. Store UTC only and re-attach `UTC` on read, so X-DATE-01 holds on the wire.
- **Client-only error codes (X-ERR-02).** `network`, `timeout`, `aborted`, `server_error`. `server_error` is an error response the client cannot read as the envelope (e.g. a proxy's 5xx HTML page), or a `code` this client build does not know yet. Each code means one thing: "offline" and "upstream timed out" are different codes (RX-ERR-13b).
- **Open item (needs an ADR).** Case conversion (X-NAM-02): camelCase on the wire via a Pydantic `alias_generator`, or snake_case on the wire converted in the client. Until decided, TS uses the generated snake_case names.

## Known gaps (rules stated but not enforced yet)

Found while distilling; each is a small follow-up ticket.

- X-LOG-02: no `request_id` middleware or client header exists.
- X-LOG-04: ruff does not select `T201`; mobile ESLint has no `no-console` (web has it).
- X-DATE-02: ruff does not select `DTZ`, which would catch naive datetimes.
- FA-PY-10: no Python type checker runs. The rules ask for type hints on every signature, but nothing verifies them (vault: `mypy --strict` in CI).
