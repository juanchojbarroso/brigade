import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { WeekNav } from "./week-nav";

describe("WeekNav", () => {
  it("links to the week before and the week after, as URLs so a week can be shared", () => {
    // Act
    render(<WeekNav weekStart="2026-07-06" />);

    // Assert
    expect(screen.getByRole("link", { name: "Previous week" }).getAttribute("href")).toBe(
      "/schedule?week=2026-06-29",
    );
    expect(screen.getByRole("link", { name: "Next week" }).getAttribute("href")).toBe(
      "/schedule?week=2026-07-13",
    );
  });

  it("names the week it is showing by its Monday", () => {
    // Act
    render(<WeekNav weekStart="2026-07-06" />);

    // Assert
    expect(screen.getByText("Week of 6 Jul 2026")).toBeTruthy();
  });
});
