import type { ShiftPublic, StaffMemberPublic } from "@brigade/api-client";

import { apiClient } from "./client";
import { fetchData } from "./request";

/** The caller's restaurant's staff members. Manager-only: a worker gets `forbidden`. */
export async function fetchStaffMembers(): Promise<StaffMemberPublic[]> {
  return (await fetchData((signal) => apiClient.GET("/staff-members", { cache: "no-store", signal }))).data;
}

/** The caller's restaurant's shifts. Manager-only: a worker gets `forbidden`. */
export async function fetchShifts(): Promise<ShiftPublic[]> {
  return (await fetchData((signal) => apiClient.GET("/shifts", { cache: "no-store", signal }))).data;
}
