import type { ApiErrorCode } from "@brigade/api-client";

// Client-only codes (X-ERR-02). `server_error`: an error response we can't read as the API's envelope (a proxy's
// 5xx HTML, or a code this build does not know yet). No `aborted`: aborts are re-thrown.
type ClientErrorCode = "network" | "timeout" | "server_error";

export type ErrorCode = ApiErrorCode | ClientErrorCode;

// UI copy comes from the code, never from the API's `message` (X-ERR-04). `Record` over the generated union: a new
// API code without a message here fails the typecheck (X-ERR-03).
const API_USER_MESSAGES: Record<ApiErrorCode, string> = {
  unauthenticated: "Pick a demo user to continue.",
  forbidden: "You don't have permission to see this.",
  not_found: "We couldn't find that. It may have been removed.",
  method_not_allowed: "The web asked the API for something it doesn't support.",
  validation_error: "Some of the data sent to the API is not valid.",
  bad_request: "The web sent the API a request it couldn't understand.",
  internal_error: "Something went wrong on our side.",
};

const CLIENT_USER_MESSAGES: Record<ClientErrorCode, string> = {
  network: "Can't reach the API. Check that it is running.",
  timeout: "The API took too long to answer. It may be waking up: retry in a minute.",
  server_error: "The API answered with an error.",
};

export const USER_MESSAGES: Record<ErrorCode, string> = { ...API_USER_MESSAGES, ...CLIENT_USER_MESSAGES };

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
  return typeof value === "string" && Object.hasOwn(API_USER_MESSAGES, value);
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
  // A caller's abort is not a failure: re-throw it (RX-ERR-09). Our own timeout is.
  if (error instanceof DOMException && error.name === "AbortError") throw error;
  if (error instanceof DOMException && error.name === "TimeoutError")
    return new AppError("timeout", error.message);
  // fetch rejects with TypeError only when the request never got an answer.
  if (error instanceof TypeError) return new AppError("network", error.message);
  return new AppError("server_error", String(error));
}
