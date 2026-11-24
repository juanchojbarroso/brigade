"use server";

import { refresh } from "next/cache";
import { cookies } from "next/headers";

import { requestSchedule } from "@/lib/api/schedule";
import { DEMO_TOKEN_COOKIE } from "@/lib/demo-token";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { parseWeekStart } from "@/lib/week";

// Shape check only at this trust boundary; the API decides whether the token belongs to a user.
const DEMO_TOKEN_PATTERN = /^[\w-]{1,128}$/;

export async function selectDemoUser(formData: FormData): Promise<void> {
  const token = formData.get("token");
  // shortcut: a bad token is dropped with no message; only a tampered form sends one (the options come from the API).
  // Return `{ errorCode }` like `generateSchedule` if the token ever comes from user input.
  if (typeof token !== "string" || !DEMO_TOKEN_PATTERN.test(token)) return;
  (await cookies()).set(DEMO_TOKEN_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
  });
}

export type GenerateScheduleState = { errorCode?: ErrorCode };

/** Solves the week in the form for the caller's restaurant (the API takes the restaurant from the token). */
export async function generateSchedule(
  _previous: GenerateScheduleState,
  formData: FormData,
): Promise<GenerateScheduleState> {
  const value = formData.get("week_start");
  // Shape check only at this trust boundary; the API decides everything else.
  const weekStart = parseWeekStart(typeof value === "string" ? value : undefined);
  if (!weekStart) return { errorCode: "validation_error" };
  try {
    await requestSchedule(weekStart);
  } catch (error) {
    return { errorCode: toAppError(error).code };
  }
  refresh();
  return {};
}
