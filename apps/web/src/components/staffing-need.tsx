import type { SlotStaffingNeedPublic, StaffingNeedPublic } from "@brigade/api-client";
import { UsersRound } from "lucide-react";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { type StaffingNeedUnavailableReason, fetchStaffingNeed } from "@/lib/api/staffing";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { STATION_LABELS, WEEKDAY_LABELS, toHourLabel } from "@/lib/labels";

const UNAVAILABLE_MESSAGES: Record<StaffingNeedUnavailableReason, string> = {
  not_signed_in: "Pick a demo user to see staffing need.",
  not_manager: "Staffing need is for managers. Switch to a manager to see it.",
};

type StaffingNeedViewProps =
  | { staffingNeed: StaffingNeedPublic }
  | { unavailable: StaffingNeedUnavailableReason }
  | { errorCode: ErrorCode };

export async function StaffingNeed(): Promise<JSX.Element> {
  const props: StaffingNeedViewProps = await fetchStaffingNeed().catch((error: unknown) => ({
    errorCode: toAppError(error).code,
  }));

  return <StaffingNeedView {...props} />;
}

export function StaffingNeedView(props: StaffingNeedViewProps): JSX.Element {
  if ("unavailable" in props) return <p role="status">{UNAVAILABLE_MESSAGES[props.unavailable]}</p>;
  if ("errorCode" in props) return <ErrorAlert code={props.errorCode} />;

  const { data } = props.staffingNeed;
  if (data.length === 0) {
    return (
      <p role="status" className="flex items-center gap-2">
        <UsersRound aria-hidden className="size-4 shrink-0" />
        No shifts or station capacities yet, so there is no staffing need to show.
      </p>
    );
  }

  // Only arranges what the API returned: the columns are the shifts and stations in the order they come.
  const shifts = uniqueBy(data, (slot) => slot.shift.id).map((slot) => slot.shift);
  const stations = uniqueBy(data, (slot) => slot.station).map((slot) => slot.station);
  const weekdays = uniqueBy(data, (slot) => slot.weekday).map((slot) => slot.weekday);
  const needBySlot = new Map(
    data.map((slot) => [slotKey(slot.weekday, slot.shift.id, slot.station), slot.staffing_need]),
  );
  const columns = shifts.flatMap((shift) => stations.map((station) => ({ shift, station })));

  return (
    <div className="overflow-x-auto">
      <table className="border-border border-collapse border text-sm tabular-nums">
        <caption className="label text-muted-foreground mb-2 text-left">
          Staffing need per slot and station
        </caption>
        <thead>
          <tr>
            <th scope="col" rowSpan={2} className="border-border bg-muted label border px-2 text-left">
              Weekday
            </th>
            {shifts.map((shift) => (
              <th
                key={shift.id}
                scope="colgroup"
                colSpan={stations.length}
                className="border-border bg-muted label border px-2"
              >
                <span className="capitalize">{shift.name}</span> {toHourLabel(shift.start_hour)}–
                {toHourLabel(shift.end_hour)}
              </th>
            ))}
          </tr>
          <tr>
            {columns.map(({ shift, station }) => (
              <th
                key={`${shift.id}-${station}`}
                scope="col"
                className="border-border bg-muted label border px-2"
              >
                {STATION_LABELS[station]}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {weekdays.map((weekday) => (
            <tr key={weekday}>
              <th scope="row" className="border-border bg-muted label border px-2 text-left">
                {WEEKDAY_LABELS[weekday]}
              </th>
              {columns.map(({ shift, station }) => (
                <td
                  key={`${shift.id}-${station}`}
                  className="border-border h-9 min-w-20 border px-2 text-center"
                >
                  {needBySlot.get(slotKey(weekday, shift.id, station))}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function StaffingNeedSkeleton(): JSX.Element {
  return (
    <div role="status" aria-busy="true" aria-label="Loading staffing need" className="hatch h-72 w-full" />
  );
}

function slotKey(weekday: string, shiftId: number, station: string): string {
  return `${weekday}/${shiftId}/${station}`;
}

function uniqueBy(
  slots: SlotStaffingNeedPublic[],
  key: (slot: SlotStaffingNeedPublic) => string | number,
): SlotStaffingNeedPublic[] {
  const seen = new Set<string | number>();
  return slots.filter((slot) => {
    const value = key(slot);
    if (seen.has(value)) return false;
    seen.add(value);
    return true;
  });
}
