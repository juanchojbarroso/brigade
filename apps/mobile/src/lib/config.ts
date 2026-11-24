// Fails fast at import (X-CFG-01). EXPO_PUBLIC_* is public (X-CFG-02): on a real device it is the laptop's LAN IP
// (or the deployed API), never localhost.
const apiUrl = process.env.EXPO_PUBLIC_API_URL;
if (!apiUrl || !/^https?:\/\/\S+$/.test(apiUrl)) {
  throw new Error("EXPO_PUBLIC_API_URL must be set to the API's http(s) URL, e.g. http://192.168.1.20:8000");
}

export const API_URL = apiUrl;
// Render's free API sleeps when idle and takes 30–60 s (sometimes more) to wake: wait past that before a timeout.
export const API_TIMEOUT_MS = 90_000;
// Weeks start on the restaurant's Monday (shortcut: both demo restaurants are in Madrid).
export const RESTAURANT_TIME_ZONE = "Europe/Madrid";
export const MAX_RETRY_COUNT = 2;
