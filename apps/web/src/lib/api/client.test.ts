import { afterEach, describe, expect, it, vi } from "vitest";

const mockCookieGet = vi.hoisted(() => vi.fn());
vi.mock("next/headers", () => ({ cookies: async () => ({ get: mockCookieGet }) }));

async function requestHealth(): Promise<Request> {
  const fetchMock = vi.fn<(request: Request) => Promise<Response>>(async () =>
    Response.json({ status: "ok" }),
  );
  vi.stubGlobal("fetch", fetchMock);
  vi.resetModules(); // the client picks up the global fetch when it is created
  const { apiClient } = await import("./client");
  await apiClient.GET("/health");
  const request = fetchMock.mock.lastCall?.[0];
  if (!request) throw new Error("the client did not call fetch");
  return request;
}

describe("apiClient", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    mockCookieGet.mockReset();
  });

  it("sends the selected demo user's token as a bearer header, so the API knows who is asking", async () => {
    // Arrange
    mockCookieGet.mockReturnValue({ value: "token-ana" });

    // Act
    const request = await requestHealth();

    // Assert
    expect(mockCookieGet).toHaveBeenCalledWith("brigade_demo_token");
    expect(request.headers.get("Authorization")).toBe("Bearer token-ana");
  });

  it("sends no Authorization header before a demo user is picked", async () => {
    // Arrange
    mockCookieGet.mockReturnValue(undefined);

    // Act
    const request = await requestHealth();

    // Assert
    expect(request.headers.has("Authorization")).toBe(false);
  });
});
