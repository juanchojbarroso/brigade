---
paths:
  - "apps/web/**"
---

# Web rules (Next.js 16, manager dashboard)

Shared rules apply first; this file only adds stack-specific rules.

Next 16 has breaking changes vs. training data. After scaffolding, read the `apps/web/AGENTS.md` that `create-next-app` generates, and the docs in `node_modules/next/dist/docs/`.

## Structure [RX-ARC-06, 01 Architecture]

- `src/app/` only routes and composes. Logic lives in `src/components/`, `src/hooks/`, `src/lib/`.
- `src/lib/api/client.ts` (Brigade client instance only; it imports `next/headers`, so it stays server-only), `src/lib/api/queries.ts` (query factory), `src/lib/config.ts`.
- `ErrorCode`, `AppError`, `parseApiError` and `toAppError` live once in `@brigade/api-client` (X-ERR-02); `src/lib/errors.ts` re-exports them and owns `USER_MESSAGES`. It is pure (no `next/*` imports), so it is testable and usable from Client Components. Each `src/lib/api/*` function calls `apiClient` through `fetchData` (or `fetchOr`, for codes that are answers, not failures) in `src/lib/api/request.ts`, which adds the timeout and the `AppError` mapping. Do not move this mapping into `client.ts`.
- Imports use `@/`, except siblings (`./`) [RX-CFG-03].
- Server Components call the API client directly. Client Components use TanStack Query.
- `"use client"` only on leaves with state, events or browser APIs [RX-RC-01]. `useSearchParams` inside `<Suspense>` [RX-RC-02].
- Shareable state (selected week, filters) lives in the URL [RX-HK-02].
- The API base URL comes from env; no secrets in `NEXT_PUBLIC_*` [RX-SEC-01]; implements X-CFG-02.

## Styling (adapted: Tailwind, plus shadcn/ui once needed, instead of CSS Modules)

- Visual decisions come from `DESIGN.md`. shadcn/ui is not installed yet: add it only when a slice needs an interactive primitive (`Dialog`, `DropdownMenu`, `Select`, `Popover`; `DESIGN.md` → Stack). From then on, add components with the official shadcn MCP or CLI and apply its brutalist pass in the same commit.
- No literal colours, spacing or radii in components. Use shadcn semantic tokens (`bg-background`, `text-muted-foreground`, `bg-primary`…) defined as CSS variables in `globals.css` [RX-CSS-01…03].
- Dark mode only redefines the tokens [RX-CSS-02]. Heatmap/chart colours are tokens too (`--chart-1…5`).
- Respect `prefers-reduced-motion` [RX-CSS-09]. Never remove focus outlines without a replacement [RX-CSS-10].

## Accessibility [RX-A11Y-*]

- One `<h1>` per screen; landmarks (`main`, `header`, `nav`).
- Every input has a `<label>`; icon buttons have `aria-label`.
- Async states use `role="status"` / `role="alert"` and `aria-busy`.
- Touch targets >= 24×24 px. The schedule grid and heatmap must not rely on colour alone (show numbers).

## Tests

Vitest + Testing Library. Query by role and accessible name; `userEvent`, not `fireEvent`.
