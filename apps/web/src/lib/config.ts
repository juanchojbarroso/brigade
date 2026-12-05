import { z } from "zod";

// Fails fast at import (X-CFG-01). NEXT_PUBLIC_* is read by its literal name so Next can inline it.
const env = z
  .object({ NEXT_PUBLIC_API_URL: z.url({ protocol: /^https?$/ }) })
  .parse({ NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL });

export const API_URL = env.NEXT_PUBLIC_API_URL;
// Render's free API sleeps when idle and takes 30–60 s (sometimes more) to wake; wait past that before a timeout.
// Keep below `maxDuration` in each page (src/app/**/page.tsx), or Vercel kills the render first.
export const API_TIMEOUT_MS = 90_000;

// Weeks start on the restaurant's Monday. shortcut: both demo restaurants are in Madrid (the API says the same in
// `RESTAURANT_TIME_ZONE`); a per-restaurant time zone arrives when a restaurant elsewhere does.
export const RESTAURANT_TIME_ZONE = "Europe/Madrid";

// The worker app (spec #6), linked from the home page. Public values, not secrets (X-CFG-02).
export const WORKER_APP_WEB_URL = "https://mobile.brigade.juanchojbarroso.com";
// The `main` EAS Update branch, resolved once from qr.expo.dev (`?projectId=…&branchId=…&format=url`). Expo Go opens
// the latest update published on it, so it does not change after a publish.
export const WORKER_APP_EXPO_GO_URL =
  "exp://u.expo.dev/bc9eb9d1-b9fb-47c3-b1c6-d4b674134960/branch/01a20eec-d010-7f49-80cb-8b011a6d2724";
