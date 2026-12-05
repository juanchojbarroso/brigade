# Brigade

**Demand-driven staff scheduling for restaurants.** Brigade turns a restaurant's website traffic into staffing needs, then lets an optimiser build the weekly schedule that covers them while respecting what each person can and wants to work.

[![api](https://github.com/juanchojbarroso/brigade/actions/workflows/api.yml/badge.svg)](https://github.com/juanchojbarroso/brigade/actions/workflows/api.yml)
[![web](https://github.com/juanchojbarroso/brigade/actions/workflows/web.yml/badge.svg)](https://github.com/juanchojbarroso/brigade/actions/workflows/web.yml)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs)
![Expo SDK 58](https://img.shields.io/badge/Expo-SDK%2058-000020?logo=expo)

|                  | Manager (web)                                                      | Worker (Expo app, also on the web)                                                                                                                                                                                                                                                              |
| ---------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **What they do** | Read demand, generate the week, review coverage and satisfaction   | Set availability, see their own shifts, move between weeks                                                                                                                                                                                                                                      |
| **Try it**       | [brigade.juanchojbarroso.com](https://brigade.juanchojbarroso.com) | In a browser: [mobile.brigade.juanchojbarroso.com](https://mobile.brigade.juanchojbarroso.com). Native, in Expo Go: [scan this QR code](https://qr.expo.dev/eas-update?projectId=bc9eb9d1-b9fb-47c3-b1c6-d4b674134960&branchId=01a20eec-d010-7f49-80cb-8b011a6d2724) (always the latest update) |

> Everything runs on free plans (Vercel, Render, Expo), no card. The API sleeps when idle: open [`/health`](https://brigade-api.onrender.com/health) a minute before showing it. Walkthrough: [`docs/demo.md`](docs/demo.md) (3 minutes).

## How it works

```mermaid
flowchart LR
    A[Visitor events<br/>visits · menu views · reservation clicks] --> B[Demand<br/>weekday × hour, last 4 weeks]
    B --> C[Staffing need<br/>per slot and station]
    C --> D[OR-Tools CP-SAT solver]
    E[Availability<br/>preferred · available · unavailable] --> D
    D --> F[Weekly schedule]
    F --> G[Shortfall<br/>need not covered]
    F --> H[Satisfaction<br/>preferred slots granted]
```

- **Demand** is the weighted sum of a restaurant's visitor events per weekday and hour, averaged over the last four weeks.
- **Staffing need** is demand divided by the station's capacity (kitchen or floor), at least one and capped.
- **The solver decides the schedule.** Hard rules are never broken: no one is placed when unavailable, over their weekly limit, twice in a day, or beyond the need. Coverage is near-hard: a **shortfall** is allowed, heavily penalised and always reported. Preferences and fair weekend sharing are soft goals.
- **Satisfaction** shows how many of each person's preferred slots they got, so a manager sees the cost of every trade-off.
- The UIs only render what the API returns. They never compute coverage or satisfaction.

## Highlights

- **Contract-first.** The API's Pydantic schemas produce the OpenAPI document, which generates `@brigade/api-client`. Web and mobile talk to the API only through it: no hand-written fetch types.
- **Multi-tenant from the first slice.** The restaurant comes from the token, never from the request. A route-coverage test fails the build if any endpoint skips authentication, and every endpoint with tenant data has cross-tenant tests.
- **One error format.** Every failure, including validation, is `{"error": {"code", "message"}}`. The clients map each code to user copy at compile time, so a new code that is not handled breaks the build.
- **Brutalist design system.** One token set ([`DESIGN.md`](DESIGN.md)) drives both the Next.js dashboard and the React Native app: hard borders, monospace, no decoration.
- **Built in small vertical slices.** Each ticket cuts API → client → UI with tests, goes through review and merges as one squash commit. The history reads as a tutorial.

## Stack

| Layer       | Tech                                                                                                |
| ----------- | --------------------------------------------------------------------------------------------------- |
| API         | FastAPI · Pydantic · SQLModel · SQLite · OR-Tools (CP-SAT) · pytest · ruff · uv                     |
| Web         | Next.js 16 · React 19 · Tailwind · Vitest (shadcn/ui planned, see `DESIGN.md` → Stack)              |
| Mobile      | Expo SDK 58 (Expo Go, and the web via react-native-web) · React Native · TanStack Query · jest-expo |
| Shared      | `@brigade/api-client`: types, errors and week helpers, generated from OpenAPI                       |
| CI / deploy | GitHub Actions · Vercel (web) · Render (API) · EAS Update (mobile, on every push that touches it)   |

## Run it locally

Needs Node (`.nvmrc`), pnpm and [uv](https://docs.astral.sh/uv/).

```sh
pnpm install
DEMO_MODE=true pnpm api   # API on :8000, seeded with two fake restaurants
pnpm web                  # manager dashboard on :3000 (NEXT_PUBLIC_API_URL in apps/web/.env)
pnpm mobile               # worker app: scan with Expo Go (EXPO_PUBLIC_API_URL = your LAN IP)
pnpm check                # format, typecheck, lint, tests and the web build
```

Open the web, pick a manager in the demo switcher, and generate a schedule. Per-app details: [`apps/api`](apps/api/README.md) · [`apps/web`](apps/web/README.md) · [`apps/mobile`](apps/mobile/README.md).

## Quality

About 350 tests across the three apps (API against a real SQLite per test, web with Testing Library, mobile with React Native Testing Library). `pnpm check` runs formatting, types, lint, tests and the production build, and CI runs the same checks, plus one that fails if the generated client is out of date.

## Demo-only limitation

With `DEMO_MODE` on, anyone who can reach the API can pick any seeded user. Tenant isolation protects data between users, not against an anonymous visitor. That is acceptable only because all data is fake and reseeded on every API start. Real login must replace it before real data goes in ([`docs/product.md`](docs/product.md)).

## Docs

- [`docs/product.md`](docs/product.md): the product brief, domain rules and tenancy checklist
- [`GLOSSARY.md`](GLOSSARY.md): the vocabulary used in code, UI and docs
- [`docs/standards/`](docs/standards/shared.md): why the rules exist, review checks, and known gaps
- [`docs/deploy.md`](docs/deploy.md): free-tier deployment, step by step
- [`docs/demo.md`](docs/demo.md): the 3-minute demo script
- [`AGENTS.md`](AGENTS.md) and [`.claude/rules/`](.claude/rules): the rules AI agents follow in this repo

## License

[MIT](LICENSE). To report a vulnerability, see [`SECURITY.md`](SECURITY.md).

_Built to learn FastAPI and Expo / React Native end to end._
