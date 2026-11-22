import { cookies } from "next/headers";

// The selected demo user's token lives in an httpOnly cookie (X-SEC-04): set by a Server Action, read on the server.
export const DEMO_TOKEN_COOKIE = "brigade_demo_token";

export async function readDemoToken(): Promise<string | undefined> {
  return (await cookies()).get(DEMO_TOKEN_COOKIE)?.value;
}
