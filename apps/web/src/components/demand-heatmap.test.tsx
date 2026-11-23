import type { DemandCellPublic, DemandPublic, Weekday } from "@brigade/api-client";
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DemandHeatmap } from "./demand-heatmap";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

const WEEKDAYS: Weekday[] = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
const HOURS = [12, 13];

function makeDemand(overrides: Partial<DemandPublic> = {}): DemandPublic {
  const zero = (hour: number): DemandCellPublic => ({ hour, demand: 0, level: 1 });
  return {
    hours: HOURS,
    rows: WEEKDAYS.map((weekday) => ({
      weekday,
      cells:
        weekday === "monday"
          ? [
              { hour: 12, demand: 7, level: 3 },
              { hour: 13, demand: 12, level: 5 },
            ]
          : HOURS.map(zero),
    })),
    levels: [
      { level: 1, min_demand: 0, max_demand: 2 },
      { level: 3, min_demand: 5, max_demand: 7 },
      { level: 5, min_demand: 10, max_demand: 12 },
    ],
    visitor_event_count: 9,
    ...overrides,
  };
}

function answerWith(status: number, data?: DemandPublic): void {
  mockGet.mockResolvedValue({ data, response: new Response(null, { status }) });
}

function answerWithError(status: number, code: string, message: string): void {
  mockGet.mockResolvedValue({
    error: { error: { code, message } },
    response: new Response(null, { status }),
  });
}

describe("DemandHeatmap", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("shows the demand the API returns in a weekday × hour grid, with the number in every cell", async () => {
    // Arrange
    answerWith(200, makeDemand());

    // Act
    render(await DemandHeatmap());

    // Assert
    const table = screen.getByRole("table", { name: "Demand per week, by weekday and hour" });
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((header) => header.textContent),
    ).toEqual(["Weekday", "12:00", "13:00"]);
    const monday = within(table).getByRole("row", { name: /Monday/ });
    expect(
      within(monday)
        .getAllByRole("cell")
        .map((cell) => cell.textContent),
    ).toEqual(["7", "12"]);
    expect(within(table).getAllByRole("rowheader")).toHaveLength(7);
    expect(mockGet).toHaveBeenCalledWith(
      "/demand",
      expect.objectContaining({ cache: "no-store", signal: expect.any(AbortSignal) }),
    );
  });

  it("shows a legend with each level's demand range, so the shades can be read without guessing", async () => {
    // Arrange
    answerWith(200, makeDemand());

    // Act
    render(await DemandHeatmap());

    // Assert
    const legend = screen.getByRole("list", { name: "Demand per week" });
    expect(
      within(legend)
        .getAllByRole("listitem")
        .map((item) => item.textContent),
    ).toEqual(["0–2", "5–7", "10–12"]);
  });

  it("says there are no visitor events yet instead of showing an all-zero grid", async () => {
    // Arrange
    answerWith(200, makeDemand({ visitor_event_count: 0 }));

    // Act
    render(await DemandHeatmap());

    // Assert
    expect(screen.getByRole("status").textContent).toContain("No visitor events in the last 4 weeks");
    expect(screen.queryByRole("table")).toBeNull();
  });

  it.each([
    ["no demo user is picked (unauthenticated)", 401, "unauthenticated", "Pick a demo user to see demand."],
    [
      "the user is a worker (forbidden)",
      403,
      "forbidden",
      "Demand is for managers. Switch to a manager to see it.",
    ],
  ])(
    "explains why there is no heatmap when %s, instead of showing an error",
    async (_case, status, code, message) => {
      // Arrange
      answerWithError(status, code, "ignored by the UI");

      // Act
      render(await DemandHeatmap());

      // Assert
      expect(screen.getByRole("status").textContent).toBe(message);
      expect(screen.queryByRole("alert")).toBeNull();
    },
  );

  it("shows an alert with a retry link when the API fails", async () => {
    // Arrange
    answerWithError(500, "internal_error", "Internal server error");

    // Act
    render(await DemandHeatmap());

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("Something went wrong on our side.");
    expect(screen.getByRole("link", { name: "Retry" })).toBeTruthy();
  });
});
