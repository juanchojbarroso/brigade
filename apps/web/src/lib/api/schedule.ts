import type { SchedulePublic } from "@brigade/api-client";

import { connection } from "next/server";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { parseApiError, toAppError } from "@/lib/errors";

/** Why the API gave no schedule without it being a failure: nobody picked (`unauthenticated`) or not a manager (`forbidden`). */
export type ScheduleUnavailableReason = "not_signed_in" | "not_manager";

export type ScheduleResult =
  { schedule: SchedulePublic } | { noSchedule: true } | { unavailable: ScheduleUnavailableReason };

/** The current user's restaurant's schedule of the week starting `weekStart` (a Monday). No schedule yet is not an error. */
export async function fetchSchedule(weekStart: string): Promise<ScheduleResult> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/schedules/{week_start}", {
      params: { path: { week_start: weekStart } },
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return { schedule: data };
    const apiError = parseApiError(error, response);
    if (apiError.code === "unauthenticated") return { unavailable: "not_signed_in" };
    if (apiError.code === "forbidden") return { unavailable: "not_manager" };
    if (apiError.code === "not_found") return { noSchedule: true };
    throw apiError;
  } catch (error) {
    throw toAppError(error);
  }
}

/** Asks the API to solve the week; it replaces that week's schedule. Throws an `AppError` if it fails. */
export async function requestSchedule(weekStart: string): Promise<void> {
  try {
    const { error, response } = await apiClient.POST("/schedules", {
      body: { week_start: weekStart },
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (!response.ok) throw parseApiError(error, response);
  } catch (error) {
    throw toAppError(error);
  }
}
