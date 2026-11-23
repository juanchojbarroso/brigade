import type { StaffMemberPublic } from "@brigade/api-client";
import { Users } from "lucide-react";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { fetchStaffMembers } from "@/lib/api/team";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { STATION_LABELS } from "@/lib/labels";

type TeamStaffListProps = { staffMembers: StaffMemberPublic[] } | { errorCode: ErrorCode };

export async function TeamStaff(): Promise<JSX.Element> {
  const props: TeamStaffListProps = await fetchStaffMembers().then(
    (staffMembers) => ({ staffMembers }),
    (error: unknown) => ({ errorCode: toAppError(error).code }),
  );

  return <TeamStaffList {...props} />;
}

export function TeamStaffList(props: TeamStaffListProps): JSX.Element {
  if ("errorCode" in props) return <ErrorAlert code={props.errorCode} retryHref="/team" />;

  // Grouping only arranges what the API returned. One group per key of the Record, so no station is ever dropped.
  return (
    <div className="grid gap-4 md:grid-cols-2">
      {Object.entries(STATION_LABELS).map(([station, label]) => {
        const members = props.staffMembers.filter((member) => member.station === station);
        return (
          <section key={station} aria-labelledby={`station-${station}`}>
            <h3 id={`station-${station}`} className="label mb-1 font-bold">
              {label} · {members.length}
            </h3>
            {members.length === 0 ? (
              <p role="status" className="flex items-center gap-2">
                <Users aria-hidden className="size-4 shrink-0" />
                No staff members at this station.
              </p>
            ) : (
              <table className="border-border w-full border-collapse border-2">
                <thead className="bg-muted">
                  <tr>
                    <th scope="col" className="label border-border border p-2 text-left">
                      Name
                    </th>
                    <th scope="col" className="label border-border border p-2 text-right">
                      Weekly limit
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {members.map((member) => (
                    <tr key={member.id}>
                      <td className="border-border border p-2">{member.name}</td>
                      <td className="border-border border p-2 text-right tabular-nums">
                        {member.weekly_limit} shifts
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        );
      })}
    </div>
  );
}

export function TeamStaffSkeleton(): JSX.Element {
  return (
    <div role="status" aria-busy="true" aria-label="Loading staff members" className="hatch h-48 w-full" />
  );
}
