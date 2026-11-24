import type { DemandPublic } from "@brigade/api-client";

import { apiClient } from "./client";
import { fetchOr } from "./request";

/** Why the API gave no demand without it being a failure: nobody picked (`unauthenticated`) or not a manager (`forbidden`). */
export type DemandUnavailableReason = "not_signed_in" | "not_manager";

export type DemandResult = { demand: DemandPublic } | { unavailable: DemandUnavailableReason };

/** The current user's restaurant's demand. The API picks the restaurant from the token. */
export async function fetchDemand(): Promise<DemandResult> {
  const answer = await fetchOr((signal) => apiClient.GET("/demand", { cache: "no-store", signal }), {
    unauthenticated: { unavailable: "not_signed_in" },
    forbidden: { unavailable: "not_manager" },
  } as const);
  return "unavailable" in answer ? answer : { demand: answer };
}
