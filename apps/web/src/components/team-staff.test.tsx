import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { TeamStaff } from "./team-staff";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

const STAFF_MEMBERS = [
  { id: 1, name: "Luis Gómez", station: "kitchen", weekly_limit: 5 },
  { id: 2, name: "Marta Vidal", station: "floor", weekly_limit: 4 },
  { id: 3, name: "Sofía Castro", station: "kitchen", weekly_limit: 3 },
];

describe("TeamStaff", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("groups the staff members the API returns by station, with their weekly limit", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { data: STAFF_MEMBERS, count: 3 }, response: new Response() });

    // Act
    render(await TeamStaff());

    // Assert
    const kitchen = screen.getByRole("region", { name: "Kitchen · 2" });
    const floor = screen.getByRole("region", { name: "Floor · 1" });
    expect(
      within(kitchen)
        .getAllByRole("row")
        .map((row) => row.textContent),
    ).toEqual(["NameWeekly limit", "Luis Gómez5 shifts", "Sofía Castro3 shifts"]);
    expect(within(floor).getByRole("cell", { name: "Marta Vidal" })).toBeTruthy();
    expect(mockGet).toHaveBeenCalledWith("/staff-members", expect.objectContaining({ cache: "no-store" }));
  });

  it("says a station has no staff members instead of showing an empty table", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { data: [STAFF_MEMBERS[1]], count: 1 }, response: new Response() });

    // Act
    render(await TeamStaff());

    // Assert
    const kitchen = screen.getByRole("region", { name: "Kitchen · 0" });
    expect(kitchen.textContent).toContain("No staff members at this station.");
  });

  it("shows the forbidden message when a worker opens the manager-only team page, with a retry on this page", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      error: { error: { code: "forbidden", message: "Forbidden" } },
      response: new Response(null, { status: 403 }),
    });

    // Act
    render(await TeamStaff());

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("You don't have permission to see this.");
    expect(screen.getByRole("link", { name: "Retry" }).getAttribute("href")).toBe("/team");
  });
});
