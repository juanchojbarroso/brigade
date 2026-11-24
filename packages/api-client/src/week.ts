const MONDAY = 1; // `Date.getUTCDay()` of a Monday
const DAYS_PER_WEEK = 7;
const MS_PER_DAY = 86_400_000;

/** The Monday of the week `now` falls in, on the restaurant's clock (`timeZone`), as `YYYY-MM-DD`: the API's week_start. */
export function currentWeekStart(now: Date, timeZone: string): string {
  // `en-CA` formats a date as YYYY-MM-DD.
  const today = new Date(`${new Intl.DateTimeFormat("en-CA", { timeZone }).format(now)}T00:00:00Z`);
  const daysSinceMonday = (today.getUTCDay() - MONDAY + DAYS_PER_WEEK) % DAYS_PER_WEEK;
  return new Date(today.getTime() - daysSinceMonday * MS_PER_DAY).toISOString().slice(0, 10);
}

function toUtcDate(isoDate: string): Date {
  return new Date(`${isoDate}T00:00:00Z`);
}

/** The Monday `weeks` weeks after (or before, if negative) `weekStart`, both as `YYYY-MM-DD`. */
export function addWeeks(weekStart: string, weeks: number): string {
  return new Date(toUtcDate(weekStart).getTime() + weeks * DAYS_PER_WEEK * MS_PER_DAY)
    .toISOString()
    .slice(0, 10);
}

// Only the UI formats dates (X-DATE-01). UTC, because a week start is a calendar date, not a moment.
const WEEK_START_FORMAT = new Intl.DateTimeFormat("en-GB", {
  day: "numeric",
  month: "short",
  year: "numeric",
  timeZone: "UTC",
});

/** A week's Monday as a person reads it, e.g. `6 Jul 2026`. */
export function formatWeekStart(weekStart: string): string {
  return WEEK_START_FORMAT.format(toUtcDate(weekStart));
}
