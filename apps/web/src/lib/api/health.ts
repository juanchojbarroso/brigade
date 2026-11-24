import type { HealthStatus } from "@brigade/api-client";

import { apiClient } from "./client";
import { fetchData } from "./request";

export async function fetchHealth(): Promise<HealthStatus> {
  return fetchData((signal) => apiClient.GET("/health", { cache: "no-store", signal }));
}
