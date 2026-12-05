# apps/mobile

Worker app. Expo SDK 58 (runs in Expo Go and on the web) · React Native · TypeScript · TanStack Query · jest-expo.

Rules: `.claude/rules/typescript.md` + `.claude/rules/mobile.md`. Talks to the API only through `@brigade/api-client`.

## Run it

1. Start the API on all interfaces: `pnpm api` (it binds `0.0.0.0`).
2. Point the app at your laptop's **LAN IP**, never `localhost` (a phone cannot reach it): copy `.env.example` to `.env` and set `EXPO_PUBLIC_API_URL`.
3. `pnpm mobile`, then scan the QR code with Expo Go. Phone and laptop must be on the same network.
4. Pick a worker, see your week. The manager generates the schedule in the web app (`/schedule`).

## On the web

The same code runs in a browser through `react-native-web`: press `w` in `pnpm mobile`, or build it with `EXPO_PUBLIC_API_URL=… pnpm --filter mobile exec expo export -p web` (output in `dist/`). It is deployed to `https://mobile.brigade.juanchojbarroso.com` (see [`docs/deploy.md`](../../docs/deploy.md)). On the web the demo token lives only in memory (`src/lib/session.web.ts`), so reloading the page signs out. The API must list the site's origin in `CORS_ORIGINS`.

`EXPO_PUBLIC_*` is public: never put a secret there.

## Test

`pnpm --filter mobile test` (jest-expo + React Native Testing Library, with the API client mocked).

## Publish for the demo (EAS Update, free plan)

Expo Go opens the published JS bundle from a QR code, against the deployed API. No store build, no paid service.

1. One time (done for this repo): `npx eas-cli login`, then in `apps/mobile` run `npx eas-cli init` and `npx eas-cli update:configure`. They write `extra.eas.projectId` and `updates.url` into `app.json`; commit that.
2. Publish, with the deployed API baked in (`EXPO_PUBLIC_*` is inlined at export time, so change it → publish again):
   `cd apps/mobile && EXPO_PUBLIC_API_URL=https://brigade-api.onrender.com npx eas-cli update --branch main --message "demo" --environment production`
3. Scan the branch's QR code with Expo Go: [`qr.expo.dev` for the `main` branch](https://qr.expo.dev/eas-update?projectId=bc9eb9d1-b9fb-47c3-b1c6-d4b674134960&branchId=01a20eec-d010-7f49-80cb-8b011a6d2724). It always opens the latest update on `main`, so it never changes after a publish (the README links to it). The branch ID comes from `npx eas-cli branch:view main`; add `&format=url` to the link to see the `exp://` URL it encodes. The EAS dashboard's update page needs an Expo login, so it is not a public link.

Updates use the `sdkVersion` runtime policy (`exposdk:58.0.0`), because that is the runtime Expo Go asks for; with `appVersion` (`1.0.0`) Expo Go gets a 404. There are no store builds. If that changes, those builds need their own policy (`fingerprint` or `appVersion`), since they will not report the SDK as their runtime.

If Expo Go can't load the update, use the fallback: `EXPO_PUBLIC_API_URL=https://brigade-api.onrender.com pnpm mobile -- --tunnel` and scan the terminal QR code. The tunnel works across networks, at the cost of a slower start.
