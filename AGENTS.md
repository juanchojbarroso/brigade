# Brigade — rules for agents

Demand-driven staff scheduling for restaurants. Learning/demo project: FastAPI + Next.js + Expo. Product context: `docs/product.md`.
Vocabulary: `GLOSSARY.md`. Use its terms in code, UI and docs (e.g. `Station`, not "role", for kitchen/floor; `StaffMember` is separate from `User`).
Design system: `DESIGN.md` (tokens, components, brutalist pass). Any UI work follows it.

**The repo starts empty on purpose.** Code is added in small vertical slices (API → client → UI), one slice per branch/PR, so a human can understand and review every step. Do not scaffold or build beyond the slice you were asked for.

## Layout

| Path                  | What                                                        | Rules                                      |
| --------------------- | ----------------------------------------------------------- | ------------------------------------------ |
| `apps/api`            | FastAPI (Python 3.12, uv). Source of truth for the contract | `.claude/rules/api.md`                     |
| `apps/web`            | Next.js 16 manager dashboard                                | `.claude/rules/typescript.md`, `web.md`    |
| `apps/mobile`         | Expo worker app (must run in Expo Go)                       | `.claude/rules/typescript.md`, `mobile.md` |
| `packages/api-client` | TS client generated from OpenAPI, shared by web and mobile  | `.claude/rules/typescript.md`              |

Each folder has a README with its planned stack. Rules in `.claude/rules/` load automatically (path-scoped) in Claude Code; other tools: read the matching file. `shared.md` applies to every path and comes first (human version: `docs/standards/shared.md`).

## Contract-first

1. API changes start in the API's Pydantic schemas. Then regenerate `packages/api-client` and commit it in the same change.
2. Web and mobile talk to the API only through `@brigade/api-client`. No hand-written fetch types.
3. The solver decides the schedule. UIs render what the API returns; they never compute coverage or satisfaction.

## Workspace

- pnpm workspaces (`pnpm-workspace.yaml`), `node-linker=hoisted` (required by Expo's Metro). Node version in `.nvmrc`.
- Python is managed with uv inside `apps/api`, not by pnpm.
- Root scripts in `package.json` are the target commands. Wire each one up when its app is created:
  `pnpm api`, `pnpm web`, `pnpm mobile`, `pnpm gen:api`, `pnpm typecheck`, `pnpm lint`, `pnpm test`, `pnpm format`, `pnpm check`.
- Scaffold with the official generators (`create-next-app`, `create-expo-app`, `uv init`). They write their own `AGENTS.md` in the app folder: keep it, and add a `CLAUDE.md` next to it containing only `@AGENTS.md`.

## Definition of done (every slice)

- Tests for the new behaviour; `pnpm check` (format, typecheck, lint, tests and the web production build) passes for the apps that exist.
- Matches the rules in `.claude/rules/` and the checklists in `docs/standards/` (Spanish; IDs `X-` shared, `RX-` React, `FA-` FastAPI, e.g. RX-ARC-02).
- Re-check against the source code standards when touching standards.
- The PR description says what the slice does, how to try it and which decisions were taken.

## Commits

Conventional Commits with the app as scope: `feat(api): …`, `fix(web): …`, `chore(mobile): …`, `docs: …`. One logical change per commit.

## Agent skills

### Issue tracker

Issues and specs live in GitHub Issues (`juanchojbarroso/brigade`), managed with `gh`; tickets are sub-issues of their spec with native "blocked by" links. See `docs/agents/issue-tracker.md`.

### Triage labels

The five default labels: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root. See `docs/agents/domain.md`.
