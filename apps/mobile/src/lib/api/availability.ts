import type { AvailabilitySlotRequest, MyAvailabilityPublic } from "@brigade/api-client";
import { queryOptions } from "@tanstack/react-query";

import { apiClient } from "./client";
import { fetchData } from "./request";

/** The signed-in worker's availability for every weekday and shift. */
export function fetchMyAvailability(signal?: AbortSignal): Promise<MyAvailabilityPublic> {
  return fetchData((timeoutSignal) => apiClient.GET("/me/availability", { signal: timeoutSignal }), signal);
}

/** Replaces the worker's whole availability; slots left out become unavailable. */
export function saveMyAvailability(slots: AvailabilitySlotRequest[]): Promise<MyAvailabilityPublic> {
  return fetchData((timeoutSignal) =>
    apiClient.PUT("/me/availability", { body: { slots }, signal: timeoutSignal }),
  );
}

export const availabilityQueries = {
  all: () => ["my-availability"] as const,
  mine: () =>
    queryOptions({
      queryKey: [...availabilityQueries.all()] as const,
      queryFn: ({ signal }) => fetchMyAvailability(signal),
    }),
};
