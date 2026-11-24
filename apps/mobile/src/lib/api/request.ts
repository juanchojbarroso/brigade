import { API_TIMEOUT_MS } from "@/lib/config";
import { AppError, parseApiError, toAppError } from "@/lib/errors";

type ApiAnswer<T> = { data?: T; error?: unknown; response: Response };

/** Runs one API call with our timeout (and the caller's abort signal) and returns its data, or throws an `AppError`. */
export async function fetchData<T>(
  call: (signal: AbortSignal) => Promise<ApiAnswer<T>>,
  signal?: AbortSignal,
): Promise<T> {
  const timeout = AbortSignal.timeout(API_TIMEOUT_MS);
  try {
    const { data, error, response } = await call(signal ? AbortSignal.any([signal, timeout]) : timeout);
    if (data !== undefined) return data;
    throw parseApiError(error, response);
  } catch (error) {
    throw toAppError(error);
  }
}

/** Like `fetchData`, but `not_found` is not a failure: it means "nothing there" and gives `null`. */
export async function fetchOrNull<T>(
  call: (signal: AbortSignal) => Promise<ApiAnswer<T>>,
  signal?: AbortSignal,
): Promise<T | null> {
  try {
    return await fetchData(call, signal);
  } catch (error) {
    if (error instanceof AppError && error.code === "not_found") return null;
    throw error;
  }
}
