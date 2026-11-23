import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CurrentUser } from "./current-user";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

// What openapi-fetch resolves with when the API answers the error envelope.
function apiError(status: number, code: string, message: string): { error: unknown; response: Response } {
  return { error: { error: { code, message } }, response: new Response(null, { status }) };
}

describe("CurrentUser", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("says who you are and where, from the API's answer for the current token", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      data: { name: "Ana Ruiz", role: "manager", restaurant_name: "Mercado Lunch Bar" },
      response: new Response(),
    });

    // Act
    render(await CurrentUser());

    // Assert
    expect(screen.getByRole("status").textContent).toBe("You are Ana Ruiz, manager at Mercado Lunch Bar.");
    expect(mockGet).toHaveBeenCalledWith("/me", expect.objectContaining({ cache: "no-store" }));
  });

  it("says you are not signed in when the API answers unauthenticated, instead of showing an error", async () => {
    // Arrange
    mockGet.mockResolvedValue(apiError(401, "unauthenticated", "Not authenticated"));

    // Act
    render(await CurrentUser());

    // Assert
    expect(screen.getByRole("status").textContent).toBe("Not signed in.");
  });

  it.each([
    [403, "forbidden", "Forbidden", "You don't have permission to see this."],
    [500, "internal_error", "Internal server error", "Something went wrong on our side."],
  ])(
    "shows the message for the error code when the API answers %i %s, never the API's own text",
    async (status, code, apiMessage, userMessage) => {
      // Arrange
      mockGet.mockResolvedValue(apiError(status, code, apiMessage));

      // Act
      render(await CurrentUser());

      // Assert
      const alert = screen.getByRole("alert");
      expect(alert.textContent).toContain(userMessage);
      expect(alert.textContent).not.toContain(apiMessage);
      expect(screen.getByRole("link", { name: "Retry" })).toBeTruthy();
    },
  );

  it.each([
    ["a body without the error envelope (e.g. a proxy's HTML page)", undefined],
    ["an envelope with a code the web does not know", { error: { code: "brand_new_code", message: "x" } }],
  ])("shows the generic API error for %s", async (_case, body) => {
    // Arrange
    mockGet.mockResolvedValue({ error: body, response: new Response(null, { status: 502 }) });

    // Act
    render(await CurrentUser());

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("The API answered with an error");
  });
});
