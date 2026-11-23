import type { Role, Station, Weekday } from "@brigade/api-client";

// UI copy comes from the client, not the API (X-DATE-03).
export const ROLE_LABELS: Record<Role, string> = {
  manager: "manager",
  worker: "worker",
};

export const STATION_LABELS: Record<Station, string> = {
  kitchen: "Kitchen",
  floor: "Floor",
};

export const WEEKDAY_LABELS: Record<Weekday, string> = {
  monday: "Monday",
  tuesday: "Tuesday",
  wednesday: "Wednesday",
  thursday: "Thursday",
  friday: "Friday",
  saturday: "Saturday",
  sunday: "Sunday",
};

/** An hour of the day (0–23) as the grid shows it, e.g. `13:00`. */
export function toHourLabel(hour: number): string {
  return `${String(hour).padStart(2, "0")}:00`;
}
