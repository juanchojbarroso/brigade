import type { MyProfilePublic } from "@brigade/api-client";
import { queryOptions } from "@tanstack/react-query";

import { apiClient } from "./client";
import { fetchData } from "./request";

/** The signed-in worker's own profile: name, restaurant, station and weekly limit. */
export function fetchMyProfile(signal?: AbortSignal): Promise<MyProfilePublic> {
  return fetchData((timeoutSignal) => apiClient.GET("/me/profile", { signal: timeoutSignal }), signal);
}

export const profileQueries = {
  all: () => ["my-profile"] as const,
  mine: () =>
    queryOptions({
      queryKey: [...profileQueries.all()] as const,
      queryFn: ({ signal }) => fetchMyProfile(signal),
    }),
};
