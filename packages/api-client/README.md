# packages/api-client

`@brigade/api-client`: TypeScript client **generated** from the API's OpenAPI schema (openapi-typescript + openapi-fetch). Shared by web and mobile.

- `openapi.json` and `src/schema.d.ts` are generated: never hand-edit them. Regenerate with `pnpm gen:api` from the repo root and commit the result with the API change (X-API-02).
- `src/index.ts` is the only hand-written file: `createApiClient(baseUrl, getToken?)` (sends `Authorization: Bearer <token>` on every request when `getToken` returns one) and named type aliases (`HealthStatus`, …). Import types from here, never redeclare them (X-API-04).
