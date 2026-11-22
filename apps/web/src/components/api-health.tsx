import type { HealthStatus } from "@brigade/api-client";
import { CircleAlert } from "lucide-react";
import type { JSX } from "react";

import { fetchHealth } from "@/lib/api/health";
import { type ErrorCode, toAppError, USER_MESSAGES } from "@/lib/errors";

type ApiHealthStatusProps = { status: HealthStatus["status"] } | { errorCode: ErrorCode };

export async function ApiHealth(): Promise<JSX.Element> {
  const props: ApiHealthStatusProps = await fetchHealth().then(
    (health) => ({ status: health.status }),
    (error: unknown) => ({ errorCode: toAppError(error).code }),
  );

  return <ApiHealthStatus {...props} />;
}

export function ApiHealthStatus(props: ApiHealthStatusProps): JSX.Element {
  if ("errorCode" in props) {
    return (
      <div
        role="alert"
        className="border-border border-l-destructive flex items-start gap-2 border-2 border-l-8 p-2"
      >
        <CircleAlert aria-hidden className="text-destructive mt-1 size-4 shrink-0" />
        <p>
          {USER_MESSAGES[props.errorCode]}{" "}
          {/* Full reload, so the server re-runs the check instead of reusing a cached payload. */}
          {/* eslint-disable-next-line @next/next/no-html-link-for-pages -- a full reload is the point */}
          <a href="/" className="text-link underline">
            Retry
          </a>
        </p>
      </div>
    );
  }

  return (
    <p role="status">
      <span className="label">API</span> <strong className="uppercase">{props.status}</strong>
    </p>
  );
}

export function ApiHealthSkeleton(): JSX.Element {
  return <div role="status" aria-busy="true" aria-label="Loading API health" className="hatch h-9 w-48" />;
}
