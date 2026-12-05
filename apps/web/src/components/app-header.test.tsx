import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { AppHeader } from "./app-header";

vi.mock("@/components/demo-user-switcher", () => ({
  DemoUserSwitcher: () => null,
  DemoUserSwitcherSkeleton: () => null,
}));

describe("AppHeader", () => {
  it("marks only the current page in the navigation, so the active item is not shown by colour alone", () => {
    // Act
    render(<AppHeader current="team" />);

    // Assert
    expect(screen.getByRole("link", { name: "Team" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("link", { name: "Home" }).hasAttribute("aria-current")).toBe(false);
  });

  it("links to the schedule page and marks it when it is the current one", () => {
    // Act
    render(<AppHeader current="schedule" />);

    // Assert
    expect(screen.getByRole("link", { name: "Schedule" }).getAttribute("href")).toBe("/schedule");
    expect(screen.getByRole("link", { name: "Schedule" }).getAttribute("aria-current")).toBe("page");
  });

  it("links to the status page, so API health has its own place outside the home page", () => {
    // Act
    render(<AppHeader current="status" />);

    // Assert
    expect(screen.getByRole("link", { name: "Status" }).getAttribute("href")).toBe("/status");
    expect(screen.getByRole("link", { name: "Status" }).getAttribute("aria-current")).toBe("page");
  });
});
