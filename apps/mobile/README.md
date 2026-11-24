# apps/mobile

Worker app. Expo SDK 58 (runs in Expo Go) · React Native · TypeScript · TanStack Query · jest-expo.

Rules: `.claude/rules/typescript.md` + `.claude/rules/mobile.md`. Talks to the API only through `@brigade/api-client`.

## Run it

1. Start the API on all interfaces: `pnpm api` (it binds `0.0.0.0`).
2. Point the app at your laptop's **LAN IP**, never `localhost` (a phone cannot reach it): copy `.env.example` to `.env` and set `EXPO_PUBLIC_API_URL`.
3. `pnpm mobile`, then scan the QR code with Expo Go. Phone and laptop must be on the same network.
4. Pick a worker, see your week. The manager generates the schedule in the web app (`/schedule`).

`EXPO_PUBLIC_*` is public: never put a secret there.

## Test

`pnpm --filter mobile test` (jest-expo + React Native Testing Library, with the API client mocked).
