import { currentWeekStart as weekStartIn } from "@brigade/api-client";

import { RESTAURANT_TIME_ZONE } from "@/lib/config";

const MONDAY = 1; // `Date.getUTCDay()` of a Monday
const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;

function toUtcDate(isoDate: string): Date {
  return new Date(`${isoDate}T00:00:00Z`);
}

function toIsoDate(date: Date): string {
  return date.toISOString().slice(0, 10);
}

/** The Monday of the week `now` falls in, on the restaurant's clock, as `YYYY-MM-DD`. */
export function currentWeekStart(now: Date): string {
  return weekStartIn(now, RESTAURANT_TIME_ZONE);
}

/** `value` if it is a real date that is a Monday (the API wants a week's Monday), else `undefined`. */
export function parseWeekStart(value: string | string[] | undefined): string | undefined {
  if (typeof value !== "string" || !ISO_DATE.test(value)) return undefined;
  const date = toUtcDate(value);
  if (Number.isNaN(date.getTime()) || toIsoDate(date) !== value) return undefined;
  return date.getUTCDay() === MONDAY ? value : undefined;
}

/** The schedule page of one week. */
export function scheduleHref(weekStart: string): string {
  return `/schedule?week=${weekStart}`;
}
