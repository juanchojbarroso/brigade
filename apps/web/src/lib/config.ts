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
