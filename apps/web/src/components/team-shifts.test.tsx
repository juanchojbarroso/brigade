import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TeamShifts } from "./team-shifts";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

describe("TeamShifts", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("lists the restaurant's shifts the API returns with their hours", async () => {
    // Arrange
    const shifts = [
      { id: 1, name: "lunch", start_hour: 11, end_hour: 16 },
      { id: 2, name: "dinner", start_hour: 17, end_hour: 23 },
    ];
    mockGet.mockResolvedValue({ data: { data: shifts, count: 2 }, response: new Response() });

    // Act
    render(await TeamShifts());

    // Assert
    expect(screen.getAllByRole("row").map((row) => row.textContent)).toEqual([
      "ShiftHours",
      "lunch11:00–16:00",
      "dinner17:00–23:00",
    ]);
    expect(mockGet).toHaveBeenCalledWith("/shifts", expect.objectContaining({ cache: "no-store" }));
  });

  it("asks to pick a user when the API answers unauthenticated", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      error: { error: { code: "unauthenticated", message: "Not authenticated" } },
      response: new Response(null, { status: 401 }),
    });

    // Act
    render(await TeamShifts());

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("Pick a demo user to continue.");
  });
});
