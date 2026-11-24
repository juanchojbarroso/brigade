import { connection } from "next/server";
import { Suspense } from "react";

import { AppHeader } from "@/components/app-header";
import { ScheduleWeek } from "@/components/schedule-week";
import { WeekNav } from "@/components/week-nav";
import { currentWeekStart, parseWeekStart } from "@/lib/week";

// Same reason as the home page: above API_TIMEOUT_MS so a cold API ends in our message. Must be a literal.
export const maxDuration = 120;

type SchedulePageProps = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default function SchedulePage({ searchParams }: SchedulePageProps) {
  return (
    <>
      <AppHeader current="schedule" />
      <main className="max-w-content mx-auto w-full px-4 py-6 md:px-6">
        <h1 className="text-4xl leading-tight font-bold uppercase">Schedule</h1>
        {/* The week comes from the URL, which is request-time data: it is read inside Suspense. */}
        <Suspense fallback={<ScheduleSkeleton />}>
          <ScheduleSection searchParams={searchParams} />
        </Suspense>
      </main>
    </>
  );
}

async function ScheduleSection({ searchParams }: SchedulePageProps) {
  const { week } = await searchParams;
  // "This week" depends on the clock, so it is request-time data: wait for the request before reading it.
  await connection();
  // An invalid or missing `?week=` falls back to the current week instead of an error page.
  const weekStart = parseWeekStart(week) ?? currentWeekStart(new Date());
  return (
    <section aria-labelledby="schedule-title" className="border-border mt-6 border-2 p-4">
      <h2 id="schedule-title" className="mb-2 text-lg font-bold uppercase">
        Weekly schedule
      </h2>
      <div className="mb-4">
        <WeekNav weekStart={weekStart} />
      </div>
      <ScheduleWeek weekStart={weekStart} />
    </section>
  );
}

function ScheduleSkeleton() {
  return (
    <div role="status" aria-busy="true" aria-label="Loading schedule" className="hatch mt-6 h-72 w-full" />
  );
}
