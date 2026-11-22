import type { DemoUserPublic, UserPublic } from "@brigade/api-client";

import { connection } from "next/server";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { AppError, toAppError } from "@/lib/errors";

/** The current user, or `null` when no demo user is picked (or the API restarted and re-seeded its tokens). */
export async function fetchMe(): Promise<UserPublic | null> {
  await connection();
  try {
    const { data, response } = await apiClient.GET("/me", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data;
    if (response.status === 401) return null;
    throw new AppError("server_error", `GET /me answered ${response.status}`);
  } catch (error) {
    throw toAppError(error);
  }
}

/** The seeded users for the switcher, or `null` when the API has DEMO_MODE off (404). */
export async function fetchDemoUsers(): Promise<DemoUserPublic[] | null> {
  await connection();
  try {
    const { data, response } = await apiClient.GET("/demo/users", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data.data;
    if (response.status === 404) return null;
    throw new AppError("server_error", `GET /demo/users answered ${response.status}`);
  } catch (error) {
    throw toAppError(error);
  }
}
