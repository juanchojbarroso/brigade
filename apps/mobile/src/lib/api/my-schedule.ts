import type { MySchedulePublic } from "@brigade/api-client";
import { queryOptions } from "@tanstack/react-query";

import { apiClient } from "./client";
import { fetchOrNull } from "./fetch-or-null";

/** The signed-in worker's own assignments of the week starting `weekStart` (a Monday), or `null` when the manager has
 * not generated that week yet. */
export function fetchMySchedule(weekStart: string, signal?: AbortSignal): Promise<MySchedulePublic | null> {
  return fetchOrNull(
    (timeoutSignal) =>
      apiClient.GET("/me/schedule/{week_start}", {
        params: { path: { week_start: weekStart } },
        signal: timeoutSignal,
      }),
    signal,
  );
}

export const scheduleQueries = {
  all: () => ["my-schedule"] as const,
  week: (weekStart: string) =>
    queryOptions({
      queryKey: [...scheduleQueries.all(), weekStart] as const,
      queryFn: ({ signal }) => fetchMySchedule(weekStart, signal),
    }),
};
