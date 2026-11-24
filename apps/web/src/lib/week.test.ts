import { addWeeks, formatWeekStart } from "@brigade/api-client";
import { describe, expect, it } from "vitest";

import { currentWeekStart, parseWeekStart, scheduleHref } from "./week";

describe("currentWeekStart", () => {
  it("is the Monday of the week the moment falls in", () => {
    // Act
    const weekStart = currentWeekStart(new Date("2026-07-08T12:00:00Z")); // a Wednesday

    // Assert
    expect(weekStart).toBe("2026-07-06");
  });

  it("is the same day when the moment is a Monday", () => {
    // Act
    const weekStart = currentWeekStart(new Date("2026-07-06T09:00:00Z"));

    // Assert
    expect(weekStart).toBe("2026-07-06");
  });

  it("uses the restaurant's clock, so late Sunday night in UTC is already next week in Madrid", () => {
    // Arrange: 22:30 UTC on Sunday 12 July is 00:30 on Monday 13 July in Madrid (UTC+2).
    const sundayNightUtc = new Date("2026-07-12T22:30:00Z");

    // Act
    const weekStart = currentWeekStart(sundayNightUtc);

    // Assert
    expect(weekStart).toBe("2026-07-13");
  });
});

describe("parseWeekStart", () => {
  it("accepts a date that is a Monday", () => {
    // Act / Assert
    expect(parseWeekStart("2026-07-06")).toBe("2026-07-06");
  });

  it.each([
    ["a day that is not a Monday", "2026-07-07"],
    ["a date that does not exist", "2026-02-30"],
    ["text that is not a date", "next week"],
    ["nothing", undefined],
    ["several values", ["2026-07-06", "2026-07-13"]],
  ])("rejects %s, so the page falls back to the current week", (_case, value) => {
    // Act / Assert
    expect(parseWeekStart(value)).toBeUndefined();
  });
});

describe("addWeeks", () => {
  it.each([
    [1, "2026-07-13"],
    [-1, "2026-06-29"],
    [0, "2026-07-06"],
  ])("moves a week start by %i weeks and stays on a Monday", (weeks, expected) => {
    // Act / Assert
    expect(addWeeks("2026-07-06", weeks)).toBe(expected);
  });

  it("crosses a year boundary", () => {
    // Act / Assert
    expect(addWeeks("2026-12-28", 1)).toBe("2027-01-04");
  });
});

describe("formatWeekStart", () => {
  it("writes the date the way a person reads it, not as the API's wire format (X-DATE-01)", () => {
    // Act / Assert
    expect(formatWeekStart("2026-07-06")).toBe("6 Jul 2026");
  });

  it("does not shift the day for a viewer in another time zone", () => {
    // Act / Assert
    expect(formatWeekStart("2026-12-28")).toBe("28 Dec 2026");
  });
});

describe("scheduleHref", () => {
  it("links to the schedule page of one week by its Monday", () => {
    // Act / Assert
    expect(scheduleHref("2026-07-06")).toBe("/schedule?week=2026-07-06");
  });
});
