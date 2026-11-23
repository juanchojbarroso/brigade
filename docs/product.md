# Brigade — product brief

**Demand-driven staff scheduling for restaurants.** Each restaurant's visitor events (visits, menu views, reservation clicks) give its demand. Demand decides the staffing need per slot and station. A solver builds the weekly schedule, placing staff members according to their availability.

Brigade is **multi-tenant**: each restaurant is a tenant, with its own users, staff members, shifts and schedule.

Terms in **bold** are defined in [`GLOSSARY.md`](../GLOSSARY.md). Use them in code, UI and docs.

## Users

- **Manager** (web): sees their restaurant's **demand**, generates and reviews the **schedule**. Not scheduled themselves in the MVP.
- **Worker** (mobile): a **user** linked to a **staff member**. Sets that staff member's **availability** and sees their **assignments**.
- A **user** has exactly one **role** (`manager` | `worker`) and belongs to exactly one **restaurant**.
- A **staff member** (station + weekly limit) is separate from a user and can exist without one. `User.staff_member_id` is optional; managers have none.

## Tenancy

- **Restaurant** is the tenant. Users, staff members, shifts, availability, visitor events and schedules all carry `restaurant_id`.
- The tenant comes from **who is calling**, never from a free choice in the request: the API resolves the current user (demo token in the MVP), and every query is scoped to that user's restaurant through one shared dependency.
- No endpoint reads across tenants. Guessing another tenant's ids gets 404, not 403, so ids don't leak.
- Shifts are per restaurant. The MVP seeds the same two for both.

### Tenant isolation checklist (hard requirement, acceptance criterion on every slice)

Restaurant A must never see or change restaurant B's data.

1. **Cross-tenant tests** on every endpoint with tenant data: a user from A asking for B's resource gets 404; A's list endpoints return no B rows.
2. **Route-coverage test**: walk every route, including those in included routers (`iter_route_contexts`, with their prefix and router-level dependencies), and fail if any `(method, path)` outside an explicit public allowlist (`GET /health`, `GET /demo/users`, the docs routes) does not depend on `current_user`, directly or through another dependency. `HEAD` counts as part of `GET`. Routes the guard cannot inspect (mounts, raw Starlette routes) count as uncovered and fail. See `apps/api/tests/test_route_coverage.py`.
3. **Aggregates filter first**: demand and the solver input filter by restaurant _before_ aggregating. Test: adding B's visitor events leaves A's demand unchanged.
4. **Solver output check**: every assignment references a staff member and a shift from the caller's restaurant; otherwise fail loudly (500 + log), never persist.
5. **Writes take the tenant from `current_user` only**: request bodies forbid extra fields, so a `restaurant_id` in the body is rejected with 422.
6. **Demo switcher** (`GET /demo/users`) is a public demo tool: it lists seeded users across restaurants and returns only what the switcher needs (name, role, restaurant name, demo token). It is a token-issuing endpoint, the one exception X-SEC-01 allows; the tokens are never logged. Everything after picking a user is scoped to that user.
7. **Demo auth is behind `DEMO_MODE`** (env flag, off by default, on only for the demo deploy). When off, `/demo/users` returns 404 and demo tokens are not accepted, so every tenant route answers 401 (fail closed). A test covers the flag-off case.

### Known demo-only limitation

With `DEMO_MODE` on, anyone who can reach the API can pick any seeded user, so tenant isolation protects data _between_ users but not _against_ an anonymous visitor. Acceptable only because all data is seeded and fake. Real login replaces the `current_user` dependency before any real restaurant data goes in.

## Domain (settled)

- **Week**: Monday to Sunday. **Shifts**: `lunch` (11–16), `dinner` (17–23). **Stations**: `kitchen`, `floor`.
- **Slot** = one shift on one weekday. **Assignment** = staff member + slot + station.
- Each **staff member** has exactly one station and a **weekly limit** (a maximum only; no minimum).
- **Availability** per slot: preferred / available / unavailable. It repeats every week until changed.
- Flow: **visitor event** → **demand** (weighted, weekday × hour, per week: the average of the last 4 weeks) → **staffing need** (per slot and station) → **schedule** → **shortfall** (need not covered).
- **Schedule**: one per restaurant per week. Generating again replaces it; there is no draft/publish.
- The solver runs per restaurant and knows nothing about tenancy. The solver decides the schedule; an LLM, if added, only translates and explains.

### Staffing need

`ceil(demand in the slot's hours ÷ station capacity)`, at least 1, capped. **Station capacity** and the cap are seeded per restaurant and not editable in the app.

### Hard rules

1. Never place a staff member in a slot they marked unavailable.
2. Never exceed a staff member's weekly limit.
3. At most one shift per staff member per day.
4. Never assign more staff to a slot and station than the staffing need (no overstaffing).

Coverage is **near-hard**: a shortfall is allowed but heavily penalised, and always reported. The solver always returns a schedule.

### Soft goals

1. Grant preferred slots.
2. Spread **weekend slots** (Friday dinner to Sunday dinner) evenly across staff members.

### Satisfaction

- Per staff member: preferred slots granted ÷ min(preferred slots marked, weekly limit).
- No preferred slots → no score (shown as "—"), excluded from team satisfaction.
- **Team satisfaction** = average of the staff members who have a score.

## Demo data

Two restaurants with different demand patterns and teams: a lunch-heavy place and a dinner-heavy place. Switching user (and therefore restaurant) visibly changes the demand and the schedule.

## Out of scope (MVP)

Real login (a demo user switcher / demo token stands in for it), draft/publish of schedules, doubles (lunch + dinner on the same day), multi-station staff, contracted minimum hours, editing station capacity in the app, shift swaps, push notifications, real data integrations (Google Business Profile, booking systems), managers with several restaurants, scheduling managers.

## How we build it

In **vertical slices**: each slice goes from API to UI, is small, is tested and gets reviewed before the next one starts. Tenancy is part of the first slice, not retrofitted. The backlog of slices lives in GitHub issues.
