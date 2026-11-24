import { currentWeekStart } from "./week";

describe("currentWeekStart", () => {
  it("is the Monday of the week for a day in the middle of it", () => {
    // Act
    const weekStart = currentWeekStart(new Date("2026-07-08T12:00:00Z")); // a Wednesday

    // Assert
    expect(weekStart).toBe("2026-07-06");
  });

  it("is that same day on a Monday", () => {
    // Act
    const weekStart = currentWeekStart(new Date("2026-07-06T12:00:00Z"));

    // Assert
    expect(weekStart).toBe("2026-07-06");
  });

  it("belongs Sunday evening to the week that is ending, not the next one", () => {
    // Act
    const weekStart = currentWeekStart(new Date("2026-07-12T20:00:00Z")); // Sunday 22:00 in Madrid

    // Assert
    expect(weekStart).toBe("2026-07-06");
  });

  it("uses the restaurant's clock, so just after midnight in Madrid is already the next week", () => {
    // Act
    const weekStart = currentWeekStart(new Date("2026-07-12T22:30:00Z")); // Monday 00:30 in Madrid

    // Assert
    expect(weekStart).toBe("2026-07-13");
  });
});
