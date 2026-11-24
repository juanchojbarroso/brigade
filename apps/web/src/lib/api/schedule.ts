import type { SchedulePublic } from "@brigade/api-client";

import { apiClient } from "./client";
import { fetchData, fetchOr } from "./request";

/** Why the API gave no schedule without it being a failure: nobody picked (`unauthenticated`) or not a manager (`forbidden`). */
export type ScheduleUnavailableReason = "not_signed_in" | "not_manager";

export type ScheduleResult =
  { schedule: SchedulePublic } | { noSchedule: true } | { unavailable: ScheduleUnavailableReason };

/** The current user's restaurant's schedule of the week starting `weekStart` (a Monday). No schedule yet is not an error. */
export async function fetchSchedule(weekStart: string): Promise<ScheduleResult> {
  const answer = await fetchOr(
    (signal) =>
      apiClient.GET("/schedules/{week_start}", {
        params: { path: { week_start: weekStart } },
        cache: "no-store",
        signal,
      }),
    {
      unauthenticated: { unavailable: "not_signed_in" },
      forbidden: { unavailable: "not_manager" },
      not_found: { noSchedule: true },
    } as const,
  );
  return "unavailable" in answer || "noSchedule" in answer ? answer : { schedule: answer };
}

/** Asks the API to solve the week; it replaces that week's schedule. Throws an `AppError` if it fails. */
export async function requestSchedule(weekStart: string): Promise<void> {
  await fetchData((signal) => apiClient.POST("/schedules", { body: { week_start: weekStart }, signal }));
}
