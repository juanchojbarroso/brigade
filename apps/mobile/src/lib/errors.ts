import type { ApiErrorCode, ClientErrorCode, ErrorCode } from "@brigade/api-client";

// The codes, `AppError` and parsing live once in `@brigade/api-client` (X-ERR-02); only the copy is per app.
export { AppError, parseApiError, toAppError, type ErrorCode } from "@brigade/api-client";

// UI copy comes from the code, never from the API's `message` (X-ERR-04). `Record` over the generated union: a new
// API code without a message here fails the typecheck (X-ERR-03).
const API_USER_MESSAGES: Record<ApiErrorCode, string> = {
  unauthenticated: "Pick who you are to continue.",
  forbidden: "This screen is for workers. Pick a worker.",
  not_found: "We couldn't find that. It may have been removed.",
  method_not_allowed: "The app asked the API for something it doesn't support.",
  validation_error: "Some of the data sent to the API is not valid.",
  conflict: "Someone else just did the same thing. Reload and try again.",
  bad_request: "The app sent the API a request it couldn't understand.",
  internal_error: "Something went wrong on our side.",
};

const CLIENT_USER_MESSAGES: Record<ClientErrorCode, string> = {
  network: "Can't reach the API. Check that it is running.",
  timeout: "The API took too long to answer. It may be waking up: try again in a minute.",
  server_error: "The API answered with an error.",
};

export const USER_MESSAGES: Record<ErrorCode, string> = { ...API_USER_MESSAGES, ...CLIENT_USER_MESSAGES };
