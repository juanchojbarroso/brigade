import type { StaffingNeedPublic } from "@brigade/api-client";

import { connection } from "next/server";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { parseApiError, toAppError } from "@/lib/errors";

/** Why the API gave no staffing need without it being a failure: nobody picked (`unauthenticated`) or not a manager (`forbidden`). */
export type StaffingNeedUnavailableReason = "not_signed_in" | "not_manager";

export type StaffingNeedResult =
  { staffingNeed: StaffingNeedPublic } | { unavailable: StaffingNeedUnavailableReason };

/** The current user's restaurant's staffing need per slot and station. The API picks the restaurant from the token. */
export async function fetchStaffingNeed(): Promise<StaffingNeedResult> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/staffing-need", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return { staffingNeed: data };
    const apiError = parseApiError(error, response);
    if (apiError.code === "unauthenticated") return { unavailable: "not_signed_in" };
    if (apiError.code === "forbidden") return { unavailable: "not_manager" };
    throw apiError;
  } catch (error) {
    throw toAppError(error);
  }
}
