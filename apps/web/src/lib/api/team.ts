import type { ShiftPublic, StaffMemberPublic } from "@brigade/api-client";

import { connection } from "next/server";

import { apiClient } from "./client";
import { API_TIMEOUT_MS } from "@/lib/config";
import { parseApiError, toAppError } from "@/lib/errors";

/** The caller's restaurant's staff members. Manager-only: a worker gets `forbidden`. */
export async function fetchStaffMembers(): Promise<StaffMemberPublic[]> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/staff-members", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data.data;
    throw parseApiError(error, response);
  } catch (error) {
    throw toAppError(error);
  }
}

/** The caller's restaurant's shifts. Manager-only: a worker gets `forbidden`. */
export async function fetchShifts(): Promise<ShiftPublic[]> {
  await connection();
  try {
    const { data, error, response } = await apiClient.GET("/shifts", {
      cache: "no-store",
      signal: AbortSignal.timeout(API_TIMEOUT_MS),
    });
    if (data) return data.data;
    throw parseApiError(error, response);
  } catch (error) {
    throw toAppError(error);
  }
}
