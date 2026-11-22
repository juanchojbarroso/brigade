import { z } from "zod";

// Fails fast at import (X-CFG-01). NEXT_PUBLIC_* is read by its literal name so Next can inline it.
const env = z
  .object({ NEXT_PUBLIC_API_URL: z.url({ protocol: /^https?$/ }) })
  .parse({ NEXT_PUBLIC_API_URL: process.env.NEXT_PUBLIC_API_URL });

export const API_URL = env.NEXT_PUBLIC_API_URL;
export const API_TIMEOUT_MS = 5_000;
