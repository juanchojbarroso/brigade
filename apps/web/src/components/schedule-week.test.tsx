import type { SchedulePublic } from "@brigade/api-client";
import { render, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ScheduleWeek } from "./schedule-week";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));
vi.mock("@/lib/actions", () => ({ generateSchedule: vi.fn() }));

const WEEK = "2026-07-06";
const LUNCH = { id: 1, name: "lunch", start_hour: 11, end_hour: 16 };
const DINNER = { id: 2, name: "dinner", start_hour: 17, end_hour: 23 };

function makeSchedule(): SchedulePublic {
  return {
    week_start: WEEK,
    generated_at: "2026-07-08T12:00:00Z",
    shifts: [LUNCH, DINNER],
    assignments: [
      { weekday: "monday", shift_id: 1, staff_member: { id: 1, name: "Luis Gómez", station: "kitchen" } },
      { weekday: "monday", shift_id: 1, staff_member: { id: 3, name: "Sofía Castro", station: "kitchen" } },
      { weekday: "monday", shift_id: 1, staff_member: { id: 2, name: "Marta Vidal", station: "floor" } },
    ],
    shortfalls: [
      { weekday: "monday", shift_id: 1, station: "kitchen", missing: 1 },
      { weekday: "tuesday", shift_id: 2, station: "floor", missing: 2 },
    ],
    satisfaction: [
      { staff_member: { id: 1, name: "Luis Gómez", station: "kitchen" }, satisfaction: 0.5 },
      { staff_member: { id: 2, name: "Marta Vidal", station: "floor" }, satisfaction: null },
      { staff_member: { id: 3, name: "Sofía Castro", station: "kitchen" }, satisfaction: 1 },
    ],
    team_satisfaction: 0.75,
  };
}

function answerWith(status: number, data?: SchedulePublic): void {
  mockGet.mockResolvedValue({ data, response: new Response(null, { status }) });
}

function answerWithError(status: number, code: string): void {
  mockGet.mockResolvedValue({
    error: { error: { code, message: "ignored by the UI" } },
    response: new Response(null, { status }),
  });
}

/** The cell in a weekday's row: columns are lunch kitchen, lunch floor, dinner kitchen, dinner floor (0–3). */
function cellAt(rowName: RegExp, column: number): HTMLElement {
  const table = screen.getByRole("table", { name: `Schedule for the week of 6 Jul 2026` });
  const cell = within(within(table).getByRole("row", { name: rowName })).getAllByRole("cell")[column];
  if (!cell) throw new Error(`no cell ${column} in the row ${rowName}`);
  return cell;
}

describe("ScheduleWeek", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("asks the API for the schedule of the week it was given", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(mockGet).toHaveBeenCalledWith(
      "/schedules/{week_start}",
      expect.objectContaining({
        params: { path: { week_start: WEEK } },
        cache: "no-store",
        signal: expect.any(AbortSignal),
      }),
    );
  });

  it("lists the staff members the API placed in each slot and station", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    const kitchenLunch = cellAt(/Monday/, 0);
    const floorLunch = cellAt(/Monday/, 1);
    expect(
      within(kitchenLunch)
        .getAllByRole("listitem")
        .map((item) => item.textContent),
    ).toEqual(["Luis Gómez", "Sofía Castro"]);
    expect(
      within(floorLunch)
        .getAllByRole("listitem")
        .map((item) => item.textContent),
    ).toEqual(["Marta Vidal"]);
    expect(
      within(screen.getByRole("table", { name: /^Schedule for the week/ })).getAllByRole("rowheader"),
    ).toHaveLength(7);
  });

  it("labels each column with its shift (name and hours) and its station", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(
      within(screen.getByRole("table", { name: /^Schedule for the week/ }))
        .getAllByRole("columnheader")
        .map((header) => header.textContent),
    ).toEqual(["Weekday", "lunch 11:00–16:00", "dinner 17:00–23:00", "Kitchen", "Floor", "Kitchen", "Floor"]);
  });

  it("says in words how many more staff members a slot needs, so the shortfall is not shown by colour alone", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(within(cellAt(/Monday/, 0)).getByText("Needs 1 more")).toBeTruthy();
    const tuesdayDinnerFloor = cellAt(/Tuesday/, 3);
    expect(within(tuesdayDinnerFloor).getByText("Needs 2 more")).toBeTruthy();
    expect(within(tuesdayDinnerFloor).queryByRole("listitem")).toBeNull();
    expect(within(cellAt(/Monday/, 1)).queryByText(/Needs/)).toBeNull();
  });

  it("offers to generate the schedule again once one exists", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(screen.getByRole("button", { name: "Generate again" })).toBeTruthy();
  });

  it("tells the manager the week has no schedule yet and offers to generate it, instead of showing an error", async () => {
    // Arrange
    answerWithError(404, "not_found");

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(screen.getByRole("status").textContent).toContain("No schedule for this week yet.");
    expect(screen.getByRole("button", { name: "Generate" })).toBeTruthy();
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.queryByRole("table")).toBeNull();
  });

  it.each([
    [
      "no demo user is picked (unauthenticated)",
      401,
      "unauthenticated",
      "Pick a demo user to see the schedule.",
    ],
    [
      "the user is a worker (forbidden)",
      403,
      "forbidden",
      "The schedule is for managers. Switch to a manager to see it.",
    ],
  ])(
    "explains why there is no schedule when %s, with no Generate button",
    async (_case, status, code, message) => {
      // Arrange
      answerWithError(status, code);

      // Act
      render(await ScheduleWeek({ weekStart: WEEK }));

      // Assert
      expect(screen.getByRole("status").textContent).toBe(message);
      expect(screen.queryByRole("button")).toBeNull();
      expect(screen.queryByRole("alert")).toBeNull();
    },
  );

  it("shows an alert whose retry link reloads this week when the API fails", async () => {
    // Arrange
    answerWithError(500, "internal_error");

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(screen.getByRole("alert").textContent).toContain("Something went wrong on our side.");
    expect(screen.getByRole("link", { name: "Retry" }).getAttribute("href")).toBe(`/schedule?week=${WEEK}`);
  });

  it("shows each staff member's satisfaction as a percentage, and a dash when they have none", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    const table = screen.getByRole("table", { name: "Satisfaction per staff member" });
    expect(within(within(table).getByRole("row", { name: /Luis Gómez/ })).getByText("50%")).toBeDefined();
    expect(within(within(table).getByRole("row", { name: /Sofía Castro/ })).getByText("100%")).toBeDefined();
    expect(within(within(table).getByRole("row", { name: /Marta Vidal/ })).getByText("—")).toBeDefined();
  });

  it("shows the team satisfaction the API computed, without computing it from the staff members", async () => {
    // Arrange: a team value that is not the average of the rows, so only showing the API's number passes.
    answerWith(200, { ...makeSchedule(), team_satisfaction: 0.6 });

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    expect(screen.getByText("Team satisfaction")).toBeDefined();
    expect(screen.getByText("60%")).toBeDefined();
  });

  it("shows a dash for the team when nobody has a score", async () => {
    // Arrange
    const schedule = makeSchedule();
    answerWith(200, {
      ...schedule,
      satisfaction: schedule.satisfaction.map((row) => ({ ...row, satisfaction: null })),
      team_satisfaction: null,
    });

    // Act
    render(await ScheduleWeek({ weekStart: WEEK }));

    // Assert
    const team = screen.getByText("Team satisfaction").parentElement;
    expect(team?.textContent).toContain("—");
  });
});
