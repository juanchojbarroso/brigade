import type { components } from "./schema";

/** The API's closed list of error codes. Clients map each one to their own user message. */
export type ApiErrorCode = components["schemas"]["ErrorCode"];

// Client-only codes (X-ERR-02), defined once for web and mobile. `server_error`: an error answer we can't read as the
// API's envelope (a proxy's 5xx HTML, or a code this build does not know yet). No `aborted`: aborts are re-thrown.
export type ClientErrorCode = "network" | "timeout" | "server_error";

export type ErrorCode = ApiErrorCode | ClientErrorCode;

// `Record` over the generated union: a new API code missing here fails the typecheck.
const API_ERROR_CODES: Record<ApiErrorCode, true> = {
  unauthenticated: true,
  forbidden: true,
  not_found: true,
  method_not_allowed: true,
  validation_error: true,
  conflict: true,
  bad_request: true,
  internal_error: true,
};

export class AppError extends Error {
  constructor(
    readonly code: ErrorCode,
    internalMessage: string,
  ) {
    super(internalMessage);
    this.name = "AppError";
  }
}

function isApiErrorCode(value: unknown): value is ApiErrorCode {
  return typeof value === "string" && Object.hasOwn(API_ERROR_CODES, value);
}

/** The `AppError` for an error answer from our API. `body` is what openapi-fetch parsed: trusted only after the guard. */
export function parseApiError(body: unknown, response: Response): AppError {
  const where = `${response.url || "API"} answered ${response.status}`;
  const error: unknown =
    typeof body === "object" && body !== null && "error" in body ? body.error : undefined;
  if (typeof error === "object" && error !== null && "code" in error && isApiErrorCode(error.code)) {
    const message = "message" in error && typeof error.message === "string" ? error.message : "";
    return new AppError(error.code, `${where}: ${error.code} ${message}`.trim());
  }
  return new AppError("server_error", `${where} without a known error code`);
}

export function toAppError(error: unknown): AppError {
  if (error instanceof AppError) return error;
  // By name only: React Native has no DOMException, and jsdom's is not an `Error`.
  const name = typeof error === "object" && error !== null && "name" in error ? error.name : undefined;
  // A caller's abort is not a failure: re-throw it (RX-ERR-09). Our own timeout is.
  if (name === "AbortError") throw error;
  if (name === "TimeoutError") return new AppError("timeout", "the request timed out");
  // fetch rejects with TypeError only when the request never got an answer.
  if (error instanceof TypeError) return new AppError("network", error.message);
  return new AppError("server_error", String(error));
}
