import {
  type AssignmentPublic,
  type SchedulePublic,
  type ShortfallPublic,
  formatWeekStart,
} from "@brigade/api-client";
import { CalendarX, TriangleAlert } from "lucide-react";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { GenerateScheduleForm } from "@/components/generate-schedule-form";
import { ScheduleSatisfaction } from "@/components/schedule-satisfaction";
import { type ScheduleUnavailableReason, fetchSchedule } from "@/lib/api/schedule";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { STATION_LABELS, WEEKDAY_LABELS, toHourLabel } from "@/lib/labels";
import { scheduleHref } from "@/lib/week";

const UNAVAILABLE_MESSAGES: Record<ScheduleUnavailableReason, string> = {
  not_signed_in: "Pick a demo user to see the schedule.",
  not_manager: "The schedule is for managers. Switch to a manager to see it.",
};

type ScheduleWeekViewProps = { weekStart: string } & (
  | { schedule: SchedulePublic }
  | { noSchedule: true }
  | { unavailable: ScheduleUnavailableReason }
  | { errorCode: ErrorCode }
);

export async function ScheduleWeek({ weekStart }: { weekStart: string }): Promise<JSX.Element> {
  const result = await fetchSchedule(weekStart).catch((error: unknown) => ({
    errorCode: toAppError(error).code,
  }));

  return <ScheduleWeekView weekStart={weekStart} {...result} />;
}

export function ScheduleWeekView(props: ScheduleWeekViewProps): JSX.Element {
  const { weekStart } = props;
  if ("unavailable" in props) return <p role="status">{UNAVAILABLE_MESSAGES[props.unavailable]}</p>;
  if ("errorCode" in props) return <ErrorAlert code={props.errorCode} retryHref={scheduleHref(weekStart)} />;

  if ("noSchedule" in props) {
    return (
      <div className="flex flex-col items-start gap-4">
        <p role="status" className="flex items-center gap-2">
          <CalendarX aria-hidden className="size-4 shrink-0" />
          No schedule for this week yet.
        </p>
        <GenerateScheduleForm weekStart={weekStart} hasSchedule={false} />
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <GenerateScheduleForm weekStart={weekStart} hasSchedule />
      <ScheduleGrid schedule={props.schedule} />
      <ScheduleSatisfaction schedule={props.schedule} />
    </div>
  );
}

function ScheduleGrid({ schedule }: { schedule: SchedulePublic }): JSX.Element {
  // Only arranges what the API returned: a column per shift and station, a row per weekday.
  const stations = Object.keys(STATION_LABELS) as (keyof typeof STATION_LABELS)[];
  const weekdays = Object.keys(WEEKDAY_LABELS) as (keyof typeof WEEKDAY_LABELS)[];
  const columns = schedule.shifts.flatMap((shift) => stations.map((station) => ({ shift, station })));
  const assigned = groupBy(schedule.assignments, (a) =>
    slotKey(a.weekday, a.shift_id, a.staff_member.station),
  );
  const shortfalls = new Map(schedule.shortfalls.map((s) => [slotKey(s.weekday, s.shift_id, s.station), s]));

  return (
    <div className="overflow-x-auto">
      <table className="border-border border-collapse border text-sm">
        <caption className="label text-muted-foreground mb-2 text-left">
          Schedule for the week of {formatWeekStart(schedule.week_start)}
        </caption>
        <thead>
          <tr>
            <th scope="col" rowSpan={2} className="border-border bg-muted label border px-2 text-left">
              Weekday
            </th>
            {schedule.shifts.map((shift) => (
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
              {columns.map(({ shift, station }) => {
                const key = slotKey(weekday, shift.id, station);
                return (
                  <td key={`${shift.id}-${station}`} className="border-border min-w-32 border p-2 align-top">
                    <SlotCell assignments={assigned.get(key) ?? []} shortfall={shortfalls.get(key)} />
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function SlotCell({
  assignments,
  shortfall,
}: {
  assignments: AssignmentPublic[];
  shortfall: ShortfallPublic | undefined;
}): JSX.Element {
  return (
    <>
      {assignments.length > 0 && (
        <ul>
          {assignments.map((assignment) => (
            <li key={assignment.staff_member.id}>{assignment.staff_member.name}</li>
          ))}
        </ul>
      )}
      {shortfall && (
        <p className="border-destructive text-destructive mt-1 flex items-center gap-1 border-l-4 pl-1 font-semibold">
          <TriangleAlert aria-hidden className="size-4 shrink-0" />
          Needs {shortfall.missing} more
        </p>
      )}
    </>
  );
}

function slotKey(weekday: string, shiftId: number, station: string): string {
  return `${weekday}/${shiftId}/${station}`;
}

function groupBy<T>(items: T[], key: (item: T) => string): Map<string, T[]> {
  const groups = new Map<string, T[]>();
  for (const item of items) {
    const group = key(item);
    const members = groups.get(group);
    if (members) members.push(item);
    else groups.set(group, [item]);
  }
  return groups;
}
