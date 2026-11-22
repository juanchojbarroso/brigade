import { beforeEach, describe, expect, it, vi } from "vitest";

import { selectDemoUser } from "./actions";

const mockCookieSet = vi.hoisted(() => vi.fn());
vi.mock("next/headers", () => ({ cookies: async () => ({ set: mockCookieSet }) }));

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
