import type { DemoUserPublic } from "@brigade/api-client";
import { queryOptions } from "@tanstack/react-query";

import { apiClient } from "./client";
import { fetchOrNull } from "./fetch-or-null";

/** The seeded users for the switcher, or `null` when the API has DEMO_MODE off (not found). */
export async function fetchDemoUsers(signal?: AbortSignal): Promise<DemoUserPublic[] | null> {
  const users = await fetchOrNull(
    (timeoutSignal) => apiClient.GET("/demo/users", { signal: timeoutSignal }),
    signal,
  );
  return users === null ? null : users.data;
}

export const userQueries = {
  all: () => ["users"] as const,
  demo: () =>
    queryOptions({
      queryKey: [...userQueries.all(), "demo"] as const,
      queryFn: ({ signal }) => fetchDemoUsers(signal),
    }),
};
