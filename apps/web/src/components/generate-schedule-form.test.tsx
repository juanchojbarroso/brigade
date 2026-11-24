import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { GenerateScheduleForm } from "./generate-schedule-form";

const mockGenerateSchedule = vi.hoisted(() => vi.fn());
vi.mock("@/lib/actions", () => ({ generateSchedule: mockGenerateSchedule }));

describe("GenerateScheduleForm", () => {
  beforeEach(() => {
    mockGenerateSchedule.mockReset();
  });

  it("sends the week it is showing, so the API solves that week and not another", async () => {
    // Arrange
    mockGenerateSchedule.mockResolvedValue({});
    render(<GenerateScheduleForm weekStart="2026-07-06" hasSchedule={false} />);

    // Act
    await userEvent.setup().click(screen.getByRole("button", { name: "Generate" }));

    // Assert
    expect(mockGenerateSchedule).toHaveBeenCalledOnce();
    expect((mockGenerateSchedule.mock.lastCall?.[1] as FormData).get("week_start")).toBe("2026-07-06");
  });

  it("is worded as a replacement when the week already has a schedule", () => {
    // Act
    render(<GenerateScheduleForm weekStart="2026-07-06" hasSchedule />);

    // Assert
    expect(screen.getByRole("button", { name: "Generate again" })).toBeTruthy();
  });

  it("shows an alert with a retry button when generating fails, so the manager can try again", async () => {
    // Arrange
    mockGenerateSchedule.mockResolvedValue({ errorCode: "internal_error" });
    render(<GenerateScheduleForm weekStart="2026-07-06" hasSchedule={false} />);

    // Act
    await userEvent.setup().click(screen.getByRole("button", { name: "Generate" }));

    // Assert
    expect((await screen.findByRole("alert")).textContent).toContain("Something went wrong on our side.");
    expect(screen.getByRole("button", { name: "Generate" })).toBeTruthy();
  });
});
