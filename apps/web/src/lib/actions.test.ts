import { beforeEach, describe, expect, it, vi } from "vitest";

import { generateSchedule, selectDemoUser } from "./actions";

const mockCookieSet = vi.hoisted(() => vi.fn());
const mockPost = vi.hoisted(() => vi.fn());
const mockRefresh = vi.hoisted(() => vi.fn());
vi.mock("next/headers", () => ({ cookies: async () => ({ set: mockCookieSet }) }));
vi.mock("next/cache", () => ({ refresh: mockRefresh }));
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { POST: mockPost } }));

function formWithToken(token: string): FormData {
  const formData = new FormData();
  formData.set("token", token);
  return formData;
}

describe("selectDemoUser", () => {
  beforeEach(() => {
    mockCookieSet.mockReset();
  });

  it("keeps the picked token in an httpOnly cookie, so the server sends it with every API request", async () => {
    // Act
    await selectDemoUser(formWithToken("token-ana"));

    // Assert
    expect(mockCookieSet).toHaveBeenCalledWith(
      "brigade_demo_token",
      "token-ana",
      expect.objectContaining({ httpOnly: true, sameSite: "lax", path: "/" }),
    );
  });

  it.each([
    ["an empty value", formWithToken("")],
    ["a value that cannot be a token", formWithToken("a b\r\nSet-Cookie: x")],
    ["no value", new FormData()],
  ])("ignores %s instead of storing it", async (_case, formData) => {
    // Act
    await selectDemoUser(formData);

    // Assert
    expect(mockCookieSet).not.toHaveBeenCalled();
  });
});

function formWithWeek(weekStart: string): FormData {
  const formData = new FormData();
  formData.set("week_start", weekStart);
  return formData;
}

describe("generateSchedule", () => {
  beforeEach(() => {
    mockPost.mockReset();
    mockRefresh.mockReset();
  });

  it("asks the API to solve the week and refreshes the page so the new schedule shows", async () => {
    // Arrange
    mockPost.mockResolvedValue({ data: {}, response: new Response(null, { status: 201 }) });

    // Act
    const state = await generateSchedule({}, formWithWeek("2026-07-06"));

    // Assert
    expect(mockPost).toHaveBeenCalledWith(
      "/schedules",
      expect.objectContaining({ body: { week_start: "2026-07-06" }, signal: expect.any(AbortSignal) }),
    );
    expect(mockRefresh).toHaveBeenCalledOnce();
    expect(state).toEqual({});
  });

  it.each([
    ["a day that is not a Monday", "2026-07-07"],
    ["text that is not a date", "next week"],
    ["an empty value", ""],
  ])("does not call the API for %s", async (_case, weekStart) => {
    // Act
    const state = await generateSchedule({}, formWithWeek(weekStart));

    // Assert
    expect(mockPost).not.toHaveBeenCalled();
    expect(state).toEqual({ errorCode: "validation_error" });
  });

  it("does not call the API when there is no week at all", async () => {
    // Act
    const state = await generateSchedule({}, new FormData());

    // Assert
    expect(mockPost).not.toHaveBeenCalled();
    expect(state).toEqual({ errorCode: "validation_error" });
  });

  it("returns the error code, not the API's message, when the API answers with an error", async () => {
    // Arrange
    mockPost.mockResolvedValue({
      error: { error: { code: "internal_error", message: "boom: SELECT secret" } },
      response: new Response(null, { status: 500 }),
    });

    // Act
    const state = await generateSchedule({}, formWithWeek("2026-07-06"));

    // Assert
    expect(state).toEqual({ errorCode: "internal_error" });
    expect(mockRefresh).not.toHaveBeenCalled();
  });
});
