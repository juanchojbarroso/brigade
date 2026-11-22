import type { DemoUserPublic } from "@brigade/api-client";
import type { JSX } from "react";

import { selectDemoUser } from "@/lib/actions";
import { fetchDemoUsers } from "@/lib/api/users";
import { readDemoToken } from "@/lib/demo-token";
import { toAppError } from "@/lib/errors";
import { ROLE_LABELS } from "@/lib/labels";

export async function DemoUserSwitcher(): Promise<JSX.Element | null> {
  const [users, selectedToken] = await Promise.all([
    // An API failure already shows as an alert with retry in the page; the switcher just stays out of the way.
    fetchDemoUsers().catch((error: unknown) => {
      toAppError(error); // re-throws an abort (RX-ERR-09)
      return null;
    }),
    readDemoToken(),
  ]);
  if (!users) return null; // DEMO_MODE is off, or the API failed

  return <DemoUserSwitcherForm users={users} selectedToken={selectedToken} />;
}

type DemoUserSwitcherFormProps = { users: DemoUserPublic[]; selectedToken: string | undefined };

export function DemoUserSwitcherForm({ users, selectedToken }: DemoUserSwitcherFormProps): JSX.Element {
  // A token the API no longer knows (it re-seeds on start) must not preselect someone else.
  const selectedUser = users.find((user) => user.demo_token === selectedToken);
  return (
    <div className="flex flex-wrap items-end gap-4">
      {selectedUser && (
        <span className="label h-9 content-center font-bold">{selectedUser.restaurant_name}</span>
      )}
      <form action={selectDemoUser} className="flex items-end gap-2">
        <div className="flex flex-col gap-1">
          <label htmlFor="demo-user" className="label">
            Demo user
          </label>
          <select
            id="demo-user"
            name="token"
            required
            defaultValue={selectedUser?.demo_token ?? ""}
            className="border-primary-foreground bg-background text-foreground h-9 border-2 px-2"
          >
            <option value="" disabled>
              Pick a user
            </option>
            {users.map((user) => (
              <option key={user.demo_token} value={user.demo_token}>
                {user.name} · {ROLE_LABELS[user.role]} · {user.restaurant_name}
              </option>
            ))}
          </select>
        </div>
        <button
          type="submit"
          className="border-primary-foreground bg-primary text-primary-foreground hover:bg-primary-foreground hover:text-primary h-9 border-2 px-3 font-semibold uppercase active:translate-x-px active:translate-y-px motion-reduce:active:translate-none"
        >
          Switch
        </button>
      </form>
    </div>
  );
}

export function DemoUserSwitcherSkeleton(): JSX.Element {
  return <div role="status" aria-busy="true" aria-label="Loading demo users" className="hatch h-9 w-80" />;
}
