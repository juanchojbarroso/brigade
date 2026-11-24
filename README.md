# Brigade

Demand-driven staff scheduling for restaurants: site analytics → staffing needs per shift → a weekly schedule optimised with OR-Tools, respecting availability and preferences.

Built slice by slice to learn FastAPI and Expo / React Native end to end.

```
Expo (worker)     ──┐
                    ├── @brigade/api-client (generated from OpenAPI) ──► FastAPI ──► SQLite
Next.js (manager) ──┘                                                      └──► OR-Tools CP-SAT
```

- Product: [`docs/product.md`](docs/product.md)
- Rules for agents: [`AGENTS.md`](AGENTS.md) and [`.claude/rules/`](.claude/rules)

## Try the demo

Everything runs on free plans (no card). Replace the URLs below with your own deploy.

- **Manager (web):** https://<vercel-project>.vercel.app
- **API:** https://<render-service>.onrender.com (warm it up first: it sleeps when idle)
- **Worker (phone):** scan the QR code with [Expo Go](https://expo.dev/go). _QR code: add it here as `docs/expo-go-qr.png` after the first `eas update` (see below)._

Script for a 3-minute walkthrough: [`docs/demo.md`](docs/demo.md).

### Demo-only limitation

Demo login (`DEMO_MODE`) lets anyone who can reach the API pick any seeded user. Tenant isolation protects data between users, not against an anonymous visitor. That is acceptable only because all data is fake and reseeded on every API start. Real login must replace it before real data goes in (see [`docs/product.md`](docs/product.md)).

## Run it locally

Needs Node (`.nvmrc`), pnpm and [uv](https://docs.astral.sh/uv/).

```sh
pnpm install
pnpm api          # API on :8000 (set DEMO_MODE=true in apps/api/.env for the demo login)
pnpm web          # manager dashboard on :3000 (NEXT_PUBLIC_API_URL in apps/web/.env)
pnpm mobile       # worker app; scan with Expo Go (EXPO_PUBLIC_API_URL = your LAN IP)
pnpm check        # format, typecheck, lint, tests, web build
```

Per-app details: [`apps/api`](apps/api/README.md), [`apps/web`](apps/web/README.md), [`apps/mobile`](apps/mobile/README.md).

## Deploy (free plans, no card)

| App        | Host                 | Config                                     | Redeploys                                  |
| ---------- | -------------------- | ------------------------------------------ | ------------------------------------------ |
| `apps/web` | Vercel Hobby         | Dashboard: root directory `apps/web`       | On every push to `main`                    |
| `apps/api` | Render free web svc. | [`render.yaml`](render.yaml) (a Blueprint) | On commits to `main` that touch `apps/api` |

Create the Render service first (the web needs its URL), then the Vercel project, then put the Vercel URL in Render's `CORS_ORIGINS`. `CORS_ORIGINS` must be a JSON list of exact origins, such as `["https://<vercel-project>.vercel.app"]`, without a trailing slash. A bare URL makes the API fail at startup (`SettingsError` on `cors_origins`); a trailing slash never matches the browser's origin. Today the health check runs on Vercel's server, so CORS only matters once the browser calls the API.

**Render (API)** environment settings:

| Setting               | Value                                     | Why                                                                                        |
| --------------------- | ----------------------------------------- | ------------------------------------------------------------------------------------------ |
| `CORS_ORIGINS`        | `["https://<vercel-project>.vercel.app"]` | JSON list of browser origins allowed to call the API. Default: `["http://localhost:3000"]` |
| `DEMO_MODE`           | `true`                                    | Turns the demo login on for this deploy only. Off by default in code                       |
| `PYTHON_VERSION`      | `3.12.11`                                 | Python that Render uses to build the `.venv`                                               |
| `UV_PYTHON_DOWNLOADS` | `never`                                   | Makes uv use Render's Python, which is still there when the app runs                       |

Build: `pip install uv && uv sync --frozen --no-dev`. Start: `.venv/bin/fastapi run app/main.py --port $PORT`. Health check: `/health`.

**Vercel (web)**: keep "Include files outside the root directory in the Build Step" on (the default). The web imports `@brigade/api-client` from `packages/`, so the build breaks without it. Environment settings:

| Setting               | Value                                   | Why                                                                      |
| --------------------- | --------------------------------------- | ------------------------------------------------------------------------ |
| `NEXT_PUBLIC_API_URL` | `https://<render-service>.onrender.com` | API base URL. Public and inlined at build time: change it, then redeploy |

Render's free plan sleeps after ~15 min idle and takes 30–60 s to wake. The web waits up to 90 s (`API_TIMEOUT_MS`; the page's `maxDuration` is 120 s, so keep Vercel's Fluid compute on, its default) and shows a loading state, then a "may be waking up" message with a retry link.

**Mobile (worker)**: published with EAS Update on Expo's free plan and opened in Expo Go. Steps and the `--tunnel` fallback: [`apps/mobile/README.md`](apps/mobile/README.md#publish-for-the-demo-eas-update-free-plan).
