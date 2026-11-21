---
paths:
  - "apps/web/**"
  - "apps/mobile/**"
  - "packages/**"
---

# TypeScript rules (web, mobile, packages)

Source: React + Next.js code standard. Full checklist: `docs/standards/react-review-checklist.md`. Rule IDs in brackets.

## Types

- No `any`; `unknown` at boundaries [TS-06]. Every `as` is followed by validation; codes arriving over the network go through a type guard [TS-16].
- String-literal unions, never `enum` [TS-08]. Lookup tables over a union use `Record<Union, X>` so the compiler forces exhaustiveness [TS-07].
- Explicit return types on exported functions [TS-10].
- **Brigade decision:** the API is ours and validates with Pydantic, so the types generated in `@brigade/api-client` ARE the domain model. No extra parse layer between our API and the UI. Import them via named aliases exported from `@brigade/api-client`. A parse layer is still required for any third-party API.

## Naming [NAM-*]

- Files kebab-case; test next to the code with the same base name (`week-grid.tsx` + `week-grid.test.tsx`).
- Named exports; `default` only where the framework requires it (Next pages/layouts, Expo Router screens).
- Verb vocabulary: `fetch`, `parse`, `to`, `require`, `pick`, `xForY`; handlers `handleX`, props `onX`.
- Booleans `is/has`. Constants `SCREAMING_SNAKE` with unit suffix (`STALE_TIME_MS`).
- Every business number (timeouts, cache times, limits) lives in `config.ts` [ARC-07].

## Errors [ERR-*]

- `AppError(code, internalMessage)` with a closed `ErrorCode` union and `Record<ErrorCode, …>` tables for user message and status. Never `throw "text"`.
- Only `userMessage` reaches the user. Each code means exactly one thing [ERR-13b].
- Re-throw `AbortError` [ERR-09]. Every visible error has a retry action [ERR-11].

## Data fetching (TanStack Query) [DAT-*]

- Query factory `xQueries.foo()` returning `queryOptions` with hierarchical keys [DAT-12].
- Pass React Query's `signal` through to the API client [DAT-11].
- `retry` only for status >= 500, never 4xx [DAT-17]. Every call has a timeout [DAT-04].

## Components and hooks [RC-_, HK-_]

- Presentational components are controlled and do not fetch [RC-04, RC-05].
- Cover the 5 UI states in this order: n/a → error without data → loading → empty → data (+ non-blocking error if a refetch failed) [RC-06]. Hooks before any early return.
- Use domain ids as `key`; `type="button"` on non-submit buttons.
