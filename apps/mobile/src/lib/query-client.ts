import { QueryClient } from "@tanstack/react-query";

import { MAX_RETRY_COUNT } from "@/lib/config";
import { AppError } from "@/lib/errors";

// Retry only what may pass by itself: a server that failed or is waking up, never a 4xx (RX-DAT-17).
function shouldRetry(failureCount: number, error: Error): boolean {
  const isServerSide =
    error instanceof AppError && (error.code === "internal_error" || error.code === "server_error");
  return isServerSide && failureCount < MAX_RETRY_COUNT;
}

export function createQueryClient(): QueryClient {
  return new QueryClient({ defaultOptions: { queries: { retry: shouldRetry } } });
}
