import { CircleAlert } from "lucide-react";
import type { JSX } from "react";

import { type ErrorCode, USER_MESSAGES } from "@/lib/errors";

// `retryHref`: the page to reload, so Retry re-runs the request that failed.
export function ErrorAlert({ code, retryHref = "/" }: { code: ErrorCode; retryHref?: string }): JSX.Element {
  return (
    <div
      role="alert"
      className="border-border border-l-destructive flex items-start gap-2 border-2 border-l-8 p-2"
    >
      <CircleAlert aria-hidden className="text-destructive mt-1 size-4 shrink-0" />
      <p>
        {USER_MESSAGES[code]}{" "}
        {/* Full reload, so the server re-runs the check instead of reusing a cached payload. */}
        <a href={retryHref} className="text-link underline">
          Retry
        </a>
      </p>
    </div>
  );
}
