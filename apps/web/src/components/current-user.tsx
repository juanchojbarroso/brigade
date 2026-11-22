import type { UserPublic } from "@brigade/api-client";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { fetchMe } from "@/lib/api/users";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { ROLE_LABELS } from "@/lib/labels";

type CurrentUserStatusProps = { user: UserPublic | null } | { errorCode: ErrorCode };

export async function CurrentUser(): Promise<JSX.Element> {
  const props: CurrentUserStatusProps = await fetchMe().then(
    (user) => ({ user }),
    (error: unknown) => ({ errorCode: toAppError(error).code }),
  );

  return <CurrentUserStatus {...props} />;
}

export function CurrentUserStatus(props: CurrentUserStatusProps): JSX.Element {
  if ("errorCode" in props) return <ErrorAlert code={props.errorCode} />;
  if (!props.user) return <p role="status">Not signed in.</p>;

  const { name, role, restaurant_name } = props.user;
  return (
    <p role="status">
      You are <strong>{name}</strong>, {ROLE_LABELS[role]} at <strong>{restaurant_name}</strong>.
    </p>
  );
}

export function CurrentUserSkeleton(): JSX.Element {
  return <div role="status" aria-busy="true" aria-label="Loading current user" className="hatch h-6 w-80" />;
}
