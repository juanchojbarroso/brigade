import type { DemandCellPublic, DemandPublic } from "@brigade/api-client";
import { ChartNoAxesColumn } from "lucide-react";
import type { JSX } from "react";

import { ErrorAlert } from "@/components/error-alert";
import { type DemandUnavailableReason, fetchDemand } from "@/lib/api/demand";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { WEEKDAY_LABELS, toHourLabel } from "@/lib/labels";

type DemandLevel = DemandCellPublic["level"];

// DESIGN.md "Demand heatmap": chart-1…5 ramp; text turns to `background` on steps 4–5 (light) and 3–5 (dark).
const LEVEL_CLASSES: Record<DemandLevel, string> = {
  1: "bg-chart-1 text-foreground",
  2: "bg-chart-2 text-foreground",
  3: "bg-chart-3 text-foreground dark:text-background",
  4: "bg-chart-4 text-background",
  5: "bg-chart-5 text-background",
};

const UNAVAILABLE_MESSAGES: Record<DemandUnavailableReason, string> = {
  not_signed_in: "Pick a demo user to see demand.",
  not_manager: "Demand is for managers. Switch to a manager to see it.",
};

type DemandHeatmapViewProps =
  { demand: DemandPublic } | { unavailable: DemandUnavailableReason } | { errorCode: ErrorCode };

export async function DemandHeatmap(): Promise<JSX.Element> {
  const props: DemandHeatmapViewProps = await fetchDemand().catch((error: unknown) => ({
    errorCode: toAppError(error).code,
  }));

  return <DemandHeatmapView {...props} />;
}

export function DemandHeatmapView(props: DemandHeatmapViewProps): JSX.Element {
  if ("unavailable" in props) return <p role="status">{UNAVAILABLE_MESSAGES[props.unavailable]}</p>;
  if ("errorCode" in props) return <ErrorAlert code={props.errorCode} />;

  const { demand } = props;
  if (demand.visitor_event_count === 0) {
    return (
      <p role="status" className="flex items-center gap-2">
        <ChartNoAxesColumn aria-hidden className="size-4 shrink-0" />
        No visitor events in the last 4 weeks, so there is no demand to show.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      {/* The grid scrolls inside its own container; the page never scrolls sideways. */}
      <div className="overflow-x-auto">
        <table className="border-border border-collapse border text-sm tabular-nums">
          <caption className="label text-muted-foreground mb-2 text-left">
            Demand per week, by weekday and hour
          </caption>
          <thead>
            <tr>
              <th scope="col" className="border-border bg-muted label border px-2 text-left">
                Weekday
              </th>
              {demand.hours.map((hour) => (
                <th key={hour} scope="col" className="border-border bg-muted border px-1 font-medium">
                  {toHourLabel(hour)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {demand.rows.map((row) => (
              <tr key={row.weekday}>
                <th scope="row" className="border-border bg-muted label border px-2 text-left">
                  {WEEKDAY_LABELS[row.weekday]}
                </th>
                {row.cells.map((cell) => (
                  <td
                    key={cell.hour}
                    className={`border-border h-9 min-w-14 border px-1 text-center ${LEVEL_CLASSES[cell.level]}`}
                  >
                    {cell.demand}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <span id="demand-levels-title" className="label">
          Demand per week
        </span>
        <ul aria-labelledby="demand-levels-title" className="flex flex-wrap gap-2">
          {demand.levels.map((level) => (
            <li key={level.level} className="flex items-center gap-1 text-sm tabular-nums">
              <span aria-hidden className={`border-border size-4 border ${LEVEL_CLASSES[level.level]}`} />
              {level.min_demand}–{level.max_demand}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export function DemandHeatmapSkeleton(): JSX.Element {
  return <div role="status" aria-busy="true" aria-label="Loading demand" className="hatch h-72 w-full" />;
}
