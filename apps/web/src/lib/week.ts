import { RESTAURANT_TIME_ZONE } from "@/lib/config";

const MONDAY = 1; // `Date.getUTCDay()` of a Monday
const DAYS_PER_WEEK = 7;
const MS_PER_DAY = 86_400_000;
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

// `en-CA` formats a date as YYYY-MM-DD.
const ISO_DATE_IN_RESTAURANT = new Intl.DateTimeFormat("en-CA", { timeZone: RESTAURANT_TIME_ZONE });

function toUtcDate(isoDate: string): Date {
  return new Date(`${isoDate}T00:00:00Z`);
}

function toIsoDate(date: Date): string {
  return date.toISOString().slice(0, 10);
}

/** The Monday of the week `now` falls in, on the restaurant's clock, as `YYYY-MM-DD`. */
export function currentWeekStart(now: Date): string {
  const today = toUtcDate(ISO_DATE_IN_RESTAURANT.format(now));
  const daysSinceMonday = (today.getUTCDay() - MONDAY + DAYS_PER_WEEK) % DAYS_PER_WEEK;
  return toIsoDate(new Date(today.getTime() - daysSinceMonday * MS_PER_DAY));
}

/** `value` if it is a real date that is a Monday (the API wants a week's Monday), else `undefined`. */
export function parseWeekStart(value: string | string[] | undefined): string | undefined {
  if (typeof value !== "string" || !ISO_DATE.test(value)) return undefined;
  const date = toUtcDate(value);
  if (Number.isNaN(date.getTime()) || toIsoDate(date) !== value) return undefined;
  return date.getUTCDay() === MONDAY ? value : undefined;
}

/** The Monday `weeks` weeks after (or before, if negative) `weekStart`. */
export function addWeeks(weekStart: string, weeks: number): string {
  return toIsoDate(new Date(toUtcDate(weekStart).getTime() + weeks * DAYS_PER_WEEK * MS_PER_DAY));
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

/** The schedule page of one week. */
export function scheduleHref(weekStart: string): string {
  return `/schedule?week=${weekStart}`;
}
