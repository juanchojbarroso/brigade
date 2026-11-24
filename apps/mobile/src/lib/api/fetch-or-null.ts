import { API_TIMEOUT_MS } from "@/lib/config";
import { parseApiError, toAppError } from "@/lib/errors";

type ApiAnswer<T> = { data?: T; error?: unknown; response: Response };

/**
 * Runs one API call with our timeout (and the caller's abort signal) and returns its data. `not_found` is not a
 * failure for these calls: it means "nothing there" and gives `null`. Any other error is thrown as an `AppError`.
 */
export async function fetchOrNull<T>(
  call: (signal: AbortSignal) => Promise<ApiAnswer<T>>,
  signal?: AbortSignal,
): Promise<T | null> {
  const timeout = AbortSignal.timeout(API_TIMEOUT_MS);
  try {
    const { data, error, response } = await call(signal ? AbortSignal.any([signal, timeout]) : timeout);
    if (data !== undefined) return data;
    const apiError = parseApiError(error, response);
    if (apiError.code === "not_found") return null;
    throw apiError;
  } catch (error) {
    throw toAppError(error);
  }
}
