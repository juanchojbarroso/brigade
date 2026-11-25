# apps/web

Manager dashboard. Next.js 16 (App Router) · TypeScript · Tailwind · TanStack Query · Vitest. shadcn/ui is planned, not installed yet (see `DESIGN.md` → Stack).

Rules: `.claude/rules/typescript.md` + `.claude/rules/web.md`.

## Run

```sh
cp apps/web/.env.example apps/web/.env.local   # NEXT_PUBLIC_API_URL, required: the app fails fast without it
pnpm api    # in one terminal
pnpm web    # in another: http://localhost:3000
```

The web talks to the API only through `@brigade/api-client` (`src/lib/api/`). Tests: `pnpm --filter web test` (Vitest + Testing Library, jsdom).
