import * as SecureStore from "expo-secure-store";

// The demo token stands in for a login: kept in SecureStore, never in AsyncStorage (X-SEC-04), and never logged.
const TOKEN_KEY = "brigade.demo_token";

export async function readToken(): Promise<string | undefined> {
  return (await SecureStore.getItemAsync(TOKEN_KEY)) ?? undefined;
}

export async function saveToken(token: string): Promise<void> {
  await SecureStore.setItemAsync(TOKEN_KEY, token);
}

export async function clearToken(): Promise<void> {
  await SecureStore.deleteItemAsync(TOKEN_KEY);
}
