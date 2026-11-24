import type { ApiErrorCode } from "@brigade/api-client";

import { connection } from "next/server";

import { API_TIMEOUT_MS } from "@/lib/config";
import { AppError, parseApiError, toAppError } from "@/lib/errors";

type ApiAnswer<T> = { data?: T; error?: unknown; response: Response };

/** Runs one API call at request time, with our timeout, and returns its data or throws an `AppError`. */
export async function fetchData<T>(call: (signal: AbortSignal) => Promise<ApiAnswer<T>>): Promise<T> {
  // Request-time data: openapi-fetch calls Math.random() per request, which cacheComponents refuses to prerender.
  await connection();
  try {
    const { data, error, response } = await call(AbortSignal.timeout(API_TIMEOUT_MS));
    if (data !== undefined) return data;
    throw parseApiError(error, response);
  } catch (error) {
    throw toAppError(error);
  }
}

/** Like `fetchData`, but the API codes in `answers` are not failures: their value is returned instead. */
export async function fetchOr<T, R>(
  call: (signal: AbortSignal) => Promise<ApiAnswer<T>>,
  answers: Partial<Record<ApiErrorCode, R>>,
): Promise<T | R> {
  try {
    return await fetchData(call);
  } catch (error) {
    if (error instanceof AppError && Object.hasOwn(answers, error.code))
      return answers[error.code as ApiErrorCode] as R;
    throw error;
  }
}
