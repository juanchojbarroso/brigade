import type { DemoUserPublic, UserPublic } from "@brigade/api-client";

import { apiClient } from "./client";
import { fetchOr } from "./request";

/** The current user, or `null` when no demo user is picked (or the API restarted and re-seeded its tokens). */
export async function fetchMe(): Promise<UserPublic | null> {
  return fetchOr((signal) => apiClient.GET("/me", { cache: "no-store", signal }), { unauthenticated: null });
}

/** The seeded users for the switcher, or `null` when the API has DEMO_MODE off (not found). */
export async function fetchDemoUsers(): Promise<DemoUserPublic[] | null> {
  const answer = await fetchOr((signal) => apiClient.GET("/demo/users", { cache: "no-store", signal }), {
    not_found: null,
  });
  return answer && answer.data;
}
