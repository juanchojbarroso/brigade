import type { HealthStatus } from "@brigade/api-client";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { AppError, toAppError } from "@/lib/errors";

export async function fetchHealth(): Promise<HealthStatus> {
  try {
    const { data, response } = await apiClient.GET("/health", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data;
    throw new AppError("server_error", `GET /health answered ${response.status}`);
  } catch (error) {
    throw toAppError(error);
  }
}
