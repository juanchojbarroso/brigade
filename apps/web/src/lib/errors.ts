// Client-only codes (X-ERR-02). `server_error`: an error response without the API's error format (e.g. a proxy's
// 5xx HTML). The generated API codes join this union with the error envelope. No `aborted`: aborts are re-thrown.
export type ErrorCode = "network" | "timeout" | "server_error";

export const USER_MESSAGES: Record<ErrorCode, string> = {
  network: "Can't reach the API. Check that it is running.",
  timeout: "The API took too long to answer. It may be waking up: retry in a minute.",
  server_error: "The API answered with an error.",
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
