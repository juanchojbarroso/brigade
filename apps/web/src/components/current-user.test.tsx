import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CurrentUser } from "./current-user";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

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

  it("says you are not signed in when the API answers 401, instead of showing an error", async () => {
    // Arrange
    mockGet.mockResolvedValue({ error: {}, response: new Response(null, { status: 401 }) });

    // Act
    render(await CurrentUser());

    // Assert
    expect(screen.getByRole("status").textContent).toBe("Not signed in.");
  });

  it("shows an alert with a retry link when the API fails", async () => {
    // Arrange
    mockGet.mockResolvedValue({ error: {}, response: new Response(null, { status: 500 }) });

    // Act
    render(await CurrentUser());

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("The API answered with an error");
    expect(screen.getByRole("link", { name: "Retry" })).toBeTruthy();
  });
});
