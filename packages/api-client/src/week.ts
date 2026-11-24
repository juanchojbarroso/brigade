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
