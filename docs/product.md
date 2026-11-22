# Brigade — product brief

**Demand-driven staff scheduling for restaurants.** The restaurant's site analytics (visits, menu views, reservation clicks) show when it gets busy. That demand decides how many kitchen and floor staff each shift needs. A solver builds the weekly schedule, respecting each person's availability and preferences.

## Users

- **Owner / manager** (web): sees demand, generates and reviews the weekly schedule.
- **Worker** (mobile): marks availability and preferences, sees their own schedule.

## Domain

- One restaurant. Week starts Monday. Shifts: `lunch` (11–16), `dinner` (17–23). Roles: `kitchen`, `floor`.
- Hard rules: never schedule someone in a slot they marked unavailable; max one shift per day; max shifts per week.
- Soft goals: grant preferred slots, spread weekend work fairly, avoid over- and under-staffing.
- If demand can't be covered, still return a schedule and say where it is short.
- The solver decides the schedule. An LLM, if added, only translates and explains.

## Out of scope (MVP)

Auth, shift swaps, push notifications, multiple restaurants.

## How we build it

In **vertical slices**: each slice goes from API to UI, is small, is tested and gets reviewed before the next one starts. The backlog of slices lives in GitHub issues.
