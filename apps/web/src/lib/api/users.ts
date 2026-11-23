import type { DemoUserPublic, UserPublic } from "@brigade/api-client";

import { connection } from "next/server";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { parseApiError, toAppError } from "@/lib/errors";

/** The current user, or `null` when no demo user is picked (or the API restarted and re-seeded its tokens). */
export async function fetchMe(): Promise<UserPublic | null> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/me", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data;
    const apiError = parseApiError(error, response);
    if (apiError.code === "unauthenticated") return null;
    throw apiError;
  } catch (error) {
    throw toAppError(error);
  }
}

/** The seeded users for the switcher, or `null` when the API has DEMO_MODE off (not found). */
export async function fetchDemoUsers(): Promise<DemoUserPublic[] | null> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/demo/users", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data.data;
    const apiError = parseApiError(error, response);
    if (apiError.code === "not_found") return null;
    throw apiError;
  } catch (error) {
    throw toAppError(error);
  }
}
