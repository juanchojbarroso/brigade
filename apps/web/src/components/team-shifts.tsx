import type { ShiftPublic } from "@brigade/api-client";
import { Clock } from "lucide-react";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { fetchShifts } from "@/lib/api/team";
import { type ErrorCode, toAppError } from "@/lib/errors";

type ShiftListProps = { shifts: ShiftPublic[] } | { errorCode: ErrorCode };

export async function TeamShifts(): Promise<JSX.Element> {
  const props: ShiftListProps = await fetchShifts().then(
    (shifts) => ({ shifts }),
    (error: unknown) => ({ errorCode: toAppError(error).code }),
  );

  return <ShiftList {...props} />;
}

function toClock(hour: number): string {
  return `${String(hour).padStart(2, "0")}:00`;
}

export function ShiftList(props: ShiftListProps): JSX.Element {
  if ("errorCode" in props) return <ErrorAlert code={props.errorCode} retryHref="/team" />;
  if (props.shifts.length === 0)
    return (
      <p role="status" className="flex items-center gap-2">
        <Clock aria-hidden className="size-4 shrink-0" />
        No shifts yet.
      </p>
    );

  return (
    <table className="border-border w-full border-collapse border-2 md:w-auto">
      <thead className="bg-muted">
        <tr>
          <th scope="col" className="label border-border border p-2 text-left">
            Shift
          </th>
          <th scope="col" className="label border-border border p-2 text-left">
            Hours
          </th>
        </tr>
      </thead>
      <tbody>
        {props.shifts.map((shift) => (
          <tr key={shift.id}>
            <td className="border-border border p-2 capitalize">{shift.name}</td>
            <td className="border-border border p-2 tabular-nums">
              {toClock(shift.start_hour)}–{toClock(shift.end_hour)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function ShiftListSkeleton(): JSX.Element {
  return <div role="status" aria-busy="true" aria-label="Loading shifts" className="hatch h-24 w-64" />;
}
