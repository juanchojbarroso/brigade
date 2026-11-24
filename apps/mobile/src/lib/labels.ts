import type { Availability, ShiftPublic, Station, Weekday } from "@brigade/api-client";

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
  return `${toShiftName(shift)} ${toHourLabel(shift.start_hour)}–${toHourLabel(shift.end_hour)}`;
}

export const AVAILABILITY_LABELS: Record<Availability, string> = {
  preferred: "Preferred",
  available: "Available",
  unavailable: "Unavailable",
};

/** The options of an availability answer, in the order the selector shows them. */
export const AVAILABILITY_OPTIONS: Availability[] = ["preferred", "available", "unavailable"];

/** A shift's name as the screen shows it, e.g. `Lunch`. */
export function toShiftName(shift: ShiftPublic): string {
  return shift.name.charAt(0).toUpperCase() + shift.name.slice(1);
}

export const SAVED_MESSAGE = "Availability saved.";

/** A weekly limit as the screen shows it, e.g. `5 shifts a week` (`1 shift a week`). */
export function toWeeklyLimitLabel(weeklyLimit: number): string {
  return `${weeklyLimit} ${weeklyLimit === 1 ? "shift" : "shifts"} a week`;
}
