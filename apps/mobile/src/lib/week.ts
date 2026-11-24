import { RESTAURANT_TIME_ZONE } from "@/lib/config";

const MONDAY = 1; // `Date.getUTCDay()` of a Monday
const DAYS_PER_WEEK = 7;
const MS_PER_DAY = 86_400_000;

// `en-CA` formats a date as YYYY-MM-DD.
const ISO_DATE_IN_RESTAURANT = new Intl.DateTimeFormat("en-CA", { timeZone: RESTAURANT_TIME_ZONE });

/** The Monday of the week `now` falls in, on the restaurant's clock, as `YYYY-MM-DD`. */
export function currentWeekStart(now: Date): string {
  const today = new Date(`${ISO_DATE_IN_RESTAURANT.format(now)}T00:00:00Z`);
  const daysSinceMonday = (today.getUTCDay() - MONDAY + DAYS_PER_WEEK) % DAYS_PER_WEEK;
  return new Date(today.getTime() - daysSinceMonday * MS_PER_DAY).toISOString().slice(0, 10);
}
