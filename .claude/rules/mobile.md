---
paths:
  - "apps/mobile/**"
---

# Mobile rules (Expo SDK 58, worker app)

Shared rules apply first; this file only adds stack-specific rules.

Expo changes every SDK: check the versioned docs (`https://docs.expo.dev/versions/v<major>.0.0/`), not memory. After scaffolding, read the `apps/mobile/AGENTS.md` that `create-expo-app` generates.

- Install native-touching packages with `npx expo install`, never plain `pnpm add`.
- Must run in **Expo Go**: no custom native code, no config plugins that need a dev build.
- Also ships as a website (`expo export -p web`, Vercel, `mobile.brigade.juanchojbarroso.com`). Anything native-only gets a `.web.ts` variant. The token on the web lives in memory only (`src/lib/session.web.ts`): SecureStore has no web build and X-SEC-04 forbids `localStorage`, so a reload signs out (X-SEC-05).
- The API base URL comes from `EXPO_PUBLIC_API_URL`; on a real device it is the laptop's LAN IP, never `localhost`. `EXPO_PUBLIC_*` is public (X-CFG-02).
- Same TS, naming, error and TanStack Query rules as `typescript.md`. Shared logic goes in `packages/`, not copied from web.
- Structure: `src/screens/` (compose only), `src/components/`, `src/hooks/`, `src/lib/{api,errors,config}.ts`.
- Visual decisions come from `DESIGN.md`. Planned: React Native Reusables + Uniwind (NativeWind v4 if Uniwind fails in Expo Go); verify in the scaffold slice and update this rule.
- Fallback styling (until then, or if Reusables fails in Expo Go): `StyleSheet.create` with values from one `src/lib/theme.ts` (colours, spacing, radii, font sizes). No literal values in components. Support light and dark via `useColorScheme`.
- Accessibility: `accessibilityRole` and `accessibilityLabel` on touchables; touch targets >= 44×44 pt (iOS HIG).
- Cover the 5 UI states (see `typescript.md`); pull-to-refresh on lists.
- Tests: jest-expo + React Native Testing Library, queries by role/label.
