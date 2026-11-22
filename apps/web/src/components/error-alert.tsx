import { CircleAlert } from "lucide-react";
import type { JSX } from "react";

import { type ErrorCode, USER_MESSAGES } from "@/lib/errors";

export function ErrorAlert({ code }: { code: ErrorCode }): JSX.Element {
  return (
    <div
      role="alert"
      className="border-border border-l-destructive flex items-start gap-2 border-2 border-l-8 p-2"
    >
      <CircleAlert aria-hidden className="text-destructive mt-1 size-4 shrink-0" />
      <p>
        {USER_MESSAGES[code]}{" "}
        {/* Full reload, so the server re-runs the check instead of reusing a cached payload. */}
        {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- a full reload is the point */}
        <a href="/" className="text-link underline">
          Retry
        </a>
      </p>
    </div>
  );
}
