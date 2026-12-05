# Deploying Brigade (free plans, no card)

| App        | Host                 | Config                                        | Redeploys                                  |
| ---------- | -------------------- | --------------------------------------------- | ------------------------------------------ |
| `apps/web` | Vercel Hobby         | Dashboard: root directory `apps/web`          | On every push to `main`                    |
| `apps/api` | Render free web svc. | [`render.yaml`](../render.yaml) (a Blueprint) | On commits to `main` that touch `apps/api` |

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

**Worker app on the web (Vercel, second project)**: root directory `apps/mobile`. [`apps/mobile/vercel.json`](../apps/mobile/vercel.json) sets the build (`expo export -p web`) and the output (`dist`). Keep "Include files outside the root directory" on, as for the web. Domain: `mobile.brigade.juanchojbarroso.com`.

| Setting               | Value                                   | Why                                                                      |
| --------------------- | --------------------------------------- | ------------------------------------------------------------------------ |
| `EXPO_PUBLIC_API_URL` | `https://<render-service>.onrender.com` | API base URL. Public and inlined at build time: change it, then redeploy |

Add `https://mobile.brigade.juanchojbarroso.com` to Render's `CORS_ORIGINS`: a browser enforces CORS, Expo Go does not. Preview deploys are not in `CORS_ORIGINS`, so they cannot call the API.

**Mobile (worker), native**: published with EAS Update on Expo's free plan and opened in Expo Go. Steps and the `--tunnel` fallback: [`apps/mobile/README.md`](../apps/mobile/README.md#publish-for-the-demo-eas-update-free-plan).
