import type { ShiftPublic, Station, Weekday } from "@brigade/api-client";

// UI copy comes from the client, not the API (X-DATE-03).
export const STATION_LABELS: Record<Station, string> = { kitchen: "Kitchen", floor: "Floor" };

export const WEEKDAY_LABELS: Record<Weekday, string> = {
  monday: "Monday",
  tuesday: "Tuesday",
  wednesday: "Wednesday",
  thursday: "Thursday",
  friday: "Friday",
  saturday: "Saturday",
  sunday: "Sunday",
};

/** An hour of the day (0–23) as the screen shows it, e.g. `13:00`. */
export function toHourLabel(hour: number): string {
  return `${String(hour).padStart(2, "0")}:00`;
}

/** The weekdays in the order a week runs, Monday first. */
export const WEEKDAYS: Weekday[] = [
  "monday",
  "tuesday",
  "wednesday",
  "thursday",
  "friday",
  "saturday",
  "sunday",
];

/** A shift as the screen shows it, e.g. `Lunch 11:00–16:00`. */
export function toShiftLabel(shift: ShiftPublic): string {
  const name = shift.name.charAt(0).toUpperCase() + shift.name.slice(1);
  return `${name} ${toHourLabel(shift.start_hour)}–${toHourLabel(shift.end_hour)}`;
}
