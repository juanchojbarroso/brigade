import type { SlotStaffingNeedPublic, StaffingNeedPublic, Weekday } from "@brigade/api-client";
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { StaffingNeed } from "./staffing-need";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

const WEEKDAYS: Weekday[] = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"];
const LUNCH = { id: 1, name: "lunch", start_hour: 11, end_hour: 16 };
const DINNER = { id: 2, name: "dinner", start_hour: 17, end_hour: 23 };

function slot(
  weekday: Weekday,
  shift: typeof LUNCH,
  station: "kitchen" | "floor",
  need: number,
): SlotStaffingNeedPublic {
  return { weekday, shift, station, demand: need * 10, staffing_need: need };
}

function makeStaffingNeed(): StaffingNeedPublic {
  const data = WEEKDAYS.flatMap((weekday) => [
    slot(weekday, LUNCH, "kitchen", weekday === "monday" ? 4 : 1),
    slot(weekday, LUNCH, "floor", weekday === "monday" ? 3 : 1),
    slot(weekday, DINNER, "kitchen", 2),
    slot(weekday, DINNER, "floor", 1),
  ]);
  return { data, count: data.length };
}

function answerWith(status: number, data?: StaffingNeedPublic): void {
  mockGet.mockResolvedValue({ data, response: new Response(null, { status }) });
}

function answerWithError(status: number, code: string, message: string): void {
  mockGet.mockResolvedValue({
    error: { error: { code, message } },
    response: new Response(null, { status }),
  });
}

describe("StaffingNeed", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("shows the staffing need the API returns for every weekday, shift and station", async () => {
    // Arrange
    answerWith(200, makeStaffingNeed());

    // Act
    render(await StaffingNeed());

    // Assert
    const table = screen.getByRole("table", { name: "Staffing need per slot and station" });
    const monday = within(table).getByRole("row", { name: /Monday/ });
    expect(
      within(monday)
        .getAllByRole("cell")
        .map((cell) => cell.textContent),
    ).toEqual(["4", "3", "2", "1"]);
    expect(within(table).getAllByRole("rowheader")).toHaveLength(7);
    expect(mockGet).toHaveBeenCalledWith(
      "/staffing-need",
      expect.objectContaining({ cache: "no-store", signal: expect.any(AbortSignal) }),
    );
  });

  it("labels each column with its shift (name and hours) and its station", async () => {
    // Arrange
    answerWith(200, makeStaffingNeed());

    // Act
    render(await StaffingNeed());

    // Assert
    const table = screen.getByRole("table", { name: "Staffing need per slot and station" });
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((header) => header.textContent),
    ).toEqual(["Weekday", "lunch 11:00–16:00", "dinner 17:00–23:00", "Kitchen", "Floor", "Kitchen", "Floor"]);
  });

  it("says there are no slots yet instead of showing an empty table", async () => {
    // Arrange
    answerWith(200, { data: [], count: 0 });

    // Act
    render(await StaffingNeed());

    // Assert
    expect(screen.getByRole("status").textContent).toContain("No shifts or station capacities yet");
    expect(screen.queryByRole("table")).toBeNull();
  });

  it.each([
    [
      "no demo user is picked (unauthenticated)",
      401,
      "unauthenticated",
      "Pick a demo user to see staffing need.",
    ],
    [
      "the user is a worker (forbidden)",
      403,
      "forbidden",
      "Staffing need is for managers. Switch to a manager to see it.",
    ],
  ])(
    "explains why there is no staffing need when %s, instead of showing an error",
    async (_case, status, code, message) => {
      // Arrange
      answerWithError(status, code, "ignored by the UI");

      // Act
      render(await StaffingNeed());

      // Assert
      expect(screen.getByRole("status").textContent).toBe(message);
      expect(screen.queryByRole("alert")).toBeNull();
    },
  );

  it("shows an alert with a retry link when the API fails", async () => {
    // Arrange
    answerWithError(500, "internal_error", "Internal server error");

    // Act
    render(await StaffingNeed());

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("Something went wrong on our side.");
    expect(screen.getByRole("link", { name: "Retry" })).toBeTruthy();
  });
});
