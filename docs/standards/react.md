# React standard (RX-), web and mobile

The rules live in `.claude/rules/typescript.md`, `web.md` and `mobile.md` (and `shared.md`). This file holds only what they leave out. Read it when reviewing a web or mobile change. Mobile follows every RX rule that is not about the DOM or Next.js.

## Why the non-obvious rules exist

- **Generated types are the domain model.** The vault puts a parse layer (`parseX`) between any external API and the UI (RX-ARC-04/05, RX-TS-03…05). Brigade's API is ours and validated by Pydantic, so the generated types are trusted. Any third-party API still gets a parse layer.
- RX-TS-07 (`Record<Union, X>`): adding a union member breaks the build wherever a label or message is missing. That is how X-ERR-03 works.
- RX-TS-16 (validate every `as`): a code from the network is just a string until a type guard narrows it. Otherwise a new API code renders `undefined`.
- RX-ERR-09 (re-throw `AbortError`): a cancelled query is not a network failure. Converting it shows "offline" to someone who just changed tabs.
- RX-DAT-11 (pass the query `signal`): cancelled queries then stop their request too.
- RX-DAT-17 (retry only ≥ 500): a 4xx retried is the same 4xx, later.
- RX-RC-06 (fixed state order: error without data → loading → empty → data): with this order, a refetch error never hides data already on screen.

## Review checks (not in the rules)

Architecture:

- RX-ARC-01/03: code is split by who runs it. The web's API client is server-only, and Server Components call it directly, never their own `/api` route.
- RX-ARC-08 / RX-SEC-07: route handlers and server actions validate their input even if the UI already does (e.g. `parseWeekStart`).

Errors:

- RX-ERR-01…04: one `AppError(code, message)`; `toAppError(unknown)` at every boundary; HTTP status → code mapped in one function (`parseApiError`).
- RX-ERR-08: log only 5xx and unexpected errors, never expected 4xx.
- RX-ERR-12: the web has `error.tsx` and `not-found.tsx` for errors outside queries.

TypeScript:

- RX-TS-01/02/09/14: `strict` + `noUncheckedIndexedAccess`; `type` over `interface`; `as const` for literal tables; `import type` for types.
- RX-TS-11/12/13: a hook exports its return type; `type XProps` when there is more than one prop; defaults in the destructuring.

Data:

- RX-DAT-05: a caching policy is explicit per call. Next.js caches nothing by default and the TanStack defaults are conservative.
- RX-DAT-13/14: view-specific options (`placeholderData: keepPreviousData`, `select`) go in the component, not in the query factory. Keep previous data while the next page or week loads.
- RX-DAT-16: one `QueryClient` per browser or app, and a new one per server request.
- RX-DAT-18: `void refetch()` when a promise is discarded on purpose.

Components and hooks:

- RX-RC-03: `React.cache` to deduplicate a fetch shared by `generateMetadata` and the page.
- RX-RC-07: one shared status or error component per app (`ErrorAlert` on web, `ErrorState` on mobile).
- RX-RC-08: wrap a third-party component once, with Brigade's fixed decisions inside.
- RX-HK-03: hooks return a named object, not a tuple.

Styling and accessibility:

- RX-CSS-05/06/07: reserve space for async content (skeletons, no layout shift); `min-width: 0` on flex children with truncating text; long text is wrapped or clamped on purpose.
- RX-CSS-13: a screen container repeated in several places becomes one component.
- RX-A11Y-01/03: `<html lang>`; landmarks (`header`, `nav`, `main`).
- RX-A11Y-05: icon-only buttons get a label; decorative icons are hidden (`aria-hidden`, or a label on the touchable in React Native).
- RX-A11Y-08: async states announce themselves (`role="status"`/`"alert"`, `accessibilityLiveRegion`).
- RX-A11Y-09/12: everything works by keyboard; contrast meets WCAG AA (the tokens in `DESIGN.md` do).

Security and tooling:

- RX-SEC-03/11: missing config fails at startup (zod); `.env.example` has placeholders only.
- RX-SEC-10: security headers (CSP, `frame-ancestors`) once the web shows anything user-generated.
- RX-CFG-01/04/05/07: separate `typecheck`, `lint`, `test` scripts; formatting and import order by tool; ESLint flat config; framework versions pinned, Node in `.nvmrc`.
- RX-CFG-10: generated files are not committed, except `packages/api-client`, which is the contract.

Tests:

- RX-TST-01/03: the test sits next to the code; `describe` names the unit.
- RX-TST-05/08/09: factories with `overrides`; `it.each` for equivalent cases; negative and edge cases.
- RX-TST-06/07: mock at the layer boundary (the API client), and assert the outgoing request (path and params), not only the result.
- RX-TST-10/11/13: silence expected noise in the test itself; fake timers for time logic; minimal global setup.
- RX-TST-12 / RX-A11Y-11: query by role and accessible name; `userEvent` over `fireEvent` where the library supports the gesture.
- RX-TST-15: every hook with logic, and the loading and error states, has a test.

## Considered and left out

- BFF and the third-party plumbing (RX-ARC-02, RX-DAT-01/02/03/06, RX-SEC-04/05/06/08): Brigade calls only its own API through `openapi-fetch`, which builds and escapes URLs.
- Images and media (RX-RC-09/10, RX-CSS-14): no user media.
- Debounce and polling (RX-HK-01, RX-DAT-15): nothing searches or updates on its own.
- Own rate limiting (RX-SEC-12): belongs in the API, with real login.
- CSS Modules details (RX-CSS-04/08/11/12): Tailwind and shadcn on web, `StyleSheet` + `theme.ts` on mobile.
