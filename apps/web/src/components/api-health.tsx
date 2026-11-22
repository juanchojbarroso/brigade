import type { HealthStatus } from "@brigade/api-client";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { fetchHealth } from "@/lib/api/health";
import { type ErrorCode, toAppError } from "@/lib/errors";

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
    return <ErrorAlert code={props.errorCode} />;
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
