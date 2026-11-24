import type { SchedulePublic } from "@brigade/api-client";
import type { JSX } from "react";

import { STATION_LABELS } from "@/lib/labels";

const NO_SCORE = "—";

/** Shows the scores the API computed: the UI only formats them. */
export function ScheduleSatisfaction({ schedule }: { schedule: SchedulePublic }): JSX.Element {
  return (
    <section aria-label="Satisfaction" className="flex flex-col gap-3">
      <p className="flex items-baseline gap-3">
        <span className="label text-muted-foreground">Team satisfaction</span>
        <span className="text-2xl font-semibold tabular-nums">{formatScore(schedule.team_satisfaction)}</span>
      </p>
      <div className="overflow-x-auto">
        <table className="border-border border-collapse border text-sm tabular-nums">
          <caption className="label text-muted-foreground mb-2 text-left">
            Satisfaction per staff member
          </caption>
          <thead>
            <tr>
              <th scope="col" className="border-border bg-muted label border px-2 text-left">
                Staff member
              </th>
              <th scope="col" className="border-border bg-muted label border px-2 text-left">
                Station
              </th>
              <th scope="col" className="border-border bg-muted label border px-2 text-right">
                Satisfaction
              </th>
            </tr>
          </thead>
          <tbody>
            {schedule.satisfaction.map(({ staff_member, satisfaction }) => (
              <tr key={staff_member.id}>
                <th scope="row" className="border-border border px-2 text-left font-normal">
                  {staff_member.name}
                </th>
                <td className="border-border border px-2">{STATION_LABELS[staff_member.station]}</td>
                <td className="border-border border px-2 text-right">{formatScore(satisfaction)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

function formatScore(score: number | null): string {
  return score === null ? NO_SCORE : `${Math.round(score * 100)}%`;
}
