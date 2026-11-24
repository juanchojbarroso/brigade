import type { StaffingNeedPublic } from "@brigade/api-client";

import { apiClient } from "./client";
import { fetchOr } from "./request";

/** Why the API gave no staffing need without it being a failure: nobody picked (`unauthenticated`) or not a manager (`forbidden`). */
export type StaffingNeedUnavailableReason = "not_signed_in" | "not_manager";

export type StaffingNeedResult =
  { staffingNeed: StaffingNeedPublic } | { unavailable: StaffingNeedUnavailableReason };

/** The current user's restaurant's staffing need per slot and station. The API picks the restaurant from the token. */
export async function fetchStaffingNeed(): Promise<StaffingNeedResult> {
  const answer = await fetchOr((signal) => apiClient.GET("/staffing-need", { cache: "no-store", signal }), {
    unauthenticated: { unavailable: "not_signed_in" },
    forbidden: { unavailable: "not_manager" },
  } as const);
  return "unavailable" in answer ? answer : { staffingNeed: answer };
}
