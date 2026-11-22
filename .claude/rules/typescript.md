---
paths:
  - "apps/web/**"
  - "apps/mobile/**"
  - "packages/**"
---

# TypeScript rules (web, mobile, packages)

Shared rules apply first; this file only adds stack-specific rules.

Source: React + Next.js code standard. Full checklist: `docs/standards/react-review-checklist.md`. Rule IDs in brackets.

## Types

- No `any`; `unknown` at boundaries [RX-TS-06]. Every `as` is followed by validation; codes arriving over the network go through a type guard [RX-TS-16].
- String-literal unions, never `enum` [RX-TS-08]. Lookup tables over a union use `Record<Union, X>` so the compiler forces exhaustiveness [RX-TS-07].
- Explicit return types on exported functions [RX-TS-10].
- **Brigade decision:** the API is ours and validates with Pydantic, so the types generated in `@brigade/api-client` ARE the domain model. No extra parse layer between our API and the UI. Import them via named aliases exported from `@brigade/api-client`. A parse layer is still required for any third-party API.

## Naming [RX-NAM-*]

- Files kebab-case; test next to the code with the same base name (`week-grid.tsx` + `week-grid.test.tsx`).
- Named exports; `default` only where the framework requires it (Next pages/layouts, Expo Router screens).
- Verb vocabulary: `fetch`, `parse`, `to`, `require`, `pick`, `xForY`; handlers `handleX`, props `onX`.
- Booleans `is/has/can` [X-NAM-03]. Constants `SCREAMING_SNAKE` with unit suffix (`STALE_TIME_MS`).
- Every business number (timeouts, cache times, limits) lives in `config.ts` [RX-ARC-07]; implements X-CFG-03.

## Errors [RX-ERR-*]

- Implements X-ERR-02/03 via `AppError(code, internalMessage)` with a closed `ErrorCode` union (generated API codes ∪ client-only codes such as network, timeout, aborted, defined once) and `Record<ErrorCode, …>` tables for user message and status. Never `throw "text"`.
- Only `userMessage` reaches the user (X-ERR-04). Each code means exactly one thing [RX-ERR-13b].
- Re-throw `AbortError` [RX-ERR-09]. Every visible error has a retry action [RX-ERR-11].

## Data fetching (TanStack Query) [RX-DAT-*]

- Query factory `xQueries.foo()` returning `queryOptions` with hierarchical keys [RX-DAT-12].
- Pass React Query's `signal` through to the API client [RX-DAT-11].
- `retry` only for status >= 500, never 4xx [RX-DAT-17]. Every call has a timeout [RX-DAT-04].

## Components and hooks [`RX-RC-*`, `RX-HK-*`]

- Presentational components are controlled and do not fetch [RX-RC-04, RX-RC-05].
- Cover the 5 UI states in this order: n/a → error without data → loading → empty → data (+ non-blocking error if a refetch failed) [RX-RC-06]. Hooks before any early return.
- Use domain ids as `key`; `type="button"` on non-submit buttons.
