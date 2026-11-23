import type { DemandPublic } from "@brigade/api-client";

import { connection } from "next/server";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { parseApiError, toAppError } from "@/lib/errors";

/** Why the API gave no demand without it being a failure: nobody picked (`unauthenticated`) or not a manager (`forbidden`). */
export type DemandUnavailableReason = "not_signed_in" | "not_manager";

export type DemandResult = { demand: DemandPublic } | { unavailable: DemandUnavailableReason };

/** The current user's restaurant's demand. The API picks the restaurant from the token. */
export async function fetchDemand(): Promise<DemandResult> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/demand", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return { demand: data };
    const apiError = parseApiError(error, response);
    if (apiError.code === "unauthenticated") return { unavailable: "not_signed_in" };
    if (apiError.code === "forbidden") return { unavailable: "not_manager" };
    throw apiError;
  } catch (error) {
    throw toAppError(error);
  }
}
