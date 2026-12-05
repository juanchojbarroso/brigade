// Web build only (Metro picks `.web.ts` on web). expo-secure-store has no web implementation, and X-SEC-04 forbids
// localStorage, so the demo token lives in memory: a reload returns to the user switcher (X-SEC-05). Never logged.
let token: string | undefined;

export async function readToken(): Promise<string | undefined> {
  return token;
}

export async function saveToken(newToken: string): Promise<void> {
  token = newToken;
}

export async function clearToken(): Promise<void> {
  token = undefined;
}
