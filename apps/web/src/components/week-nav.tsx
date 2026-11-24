import { addWeeks, formatWeekStart } from "@brigade/api-client";
import { ChevronLeft, ChevronRight } from "lucide-react";
import Link from "next/link";
import type { JSX } from "react";

import { scheduleHref } from "@/lib/week";

const LINK_CLASSES =
  "border-border hover:bg-primary hover:text-primary-foreground flex h-9 items-center gap-1 border-2 px-3 font-semibold uppercase";

/** Moves between weeks through the URL (`?week=<Monday>`), so a week can be shared. */
export function WeekNav({ weekStart }: { weekStart: string }): JSX.Element {
  return (
    <nav aria-label="Week" className="flex flex-wrap items-center gap-2">
      <Link href={scheduleHref(addWeeks(weekStart, -1))} className={LINK_CLASSES}>
        <ChevronLeft aria-hidden className="size-4 shrink-0" />
        Previous week
      </Link>
      <span className="label px-2 font-bold tabular-nums">Week of {formatWeekStart(weekStart)}</span>
      <Link href={scheduleHref(addWeeks(weekStart, 1))} className={LINK_CLASSES}>
        Next week
        <ChevronRight aria-hidden className="size-4 shrink-0" />
      </Link>
    </nav>
  );
}
