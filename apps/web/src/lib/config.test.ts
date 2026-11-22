import { afterEach, describe, expect, it, vi } from "vitest";

// config.ts reads the env once at import, so each test re-imports it after stubbing.
async function importConfig() {
  vi.resetModules();
  return import("./config");
}

describe("config", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("takes the API base URL from NEXT_PUBLIC_API_URL, so each deploy points at its own API", async () => {
    // Arrange
    vi.stubEnv("NEXT_PUBLIC_API_URL", "https://brigade-api.onrender.com");

    // Act
    const { API_URL } = await importConfig();

    // Assert
    expect(API_URL).toBe("https://brigade-api.onrender.com");
  });

  it("fails at startup when NEXT_PUBLIC_API_URL is missing, instead of calling a wrong host", async () => {
    // Arrange
    vi.stubEnv("NEXT_PUBLIC_API_URL", undefined);

    // Act / Assert
    await expect(importConfig()).rejects.toThrow(/NEXT_PUBLIC_API_URL/);
  });
});
