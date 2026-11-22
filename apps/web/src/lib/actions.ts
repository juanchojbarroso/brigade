"use server";

import { cookies } from "next/headers";

import { DEMO_TOKEN_COOKIE } from "@/lib/demo-token";

// Shape check only at this trust boundary; the API decides whether the token belongs to a user.
const DEMO_TOKEN_PATTERN = /^[\w-]{1,128}$/;

export async function selectDemoUser(formData: FormData): Promise<void> {
  const token = formData.get("token");
  if (typeof token !== "string" || !DEMO_TOKEN_PATTERN.test(token)) return;
  (await cookies()).set(DEMO_TOKEN_COOKIE, token, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
  });
}
