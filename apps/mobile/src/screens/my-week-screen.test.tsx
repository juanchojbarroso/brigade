import type { MySchedulePublic } from "@brigade/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react-native";
import type { ReactElement } from "react";
import { AppState, type AppStateStatus } from "react-native";

import { MyWeekScreen } from "./my-week-screen";

const mockGet = jest.fn();
jest.mock("@/lib/api/client", () => ({ apiClient: { GET: (...args: unknown[]) => mockGet(...args) } }));

const LUNCH = { id: 1, name: "lunch", start_hour: 11, end_hour: 16 };
const DINNER = { id: 2, name: "dinner", start_hour: 17, end_hour: 23 };

function makeSchedule(overrides: Partial<MySchedulePublic> = {}): MySchedulePublic {
  return {
    week_start: "2026-07-06",
    generated_at: "2026-07-08T12:00:00Z",
    shifts: [LUNCH, DINNER],
    assignments: [
      { weekday: "monday", shift_id: 1, station: "kitchen" },
      { weekday: "thursday", shift_id: 2, station: "kitchen" },
    ],
    ...overrides,
  };
}

function answerWith(status: number, data?: MySchedulePublic): void {
  mockGet.mockResolvedValue({ data, response: new Response(null, { status }) });
}

function answerWithError(status: number, code: string): void {
  mockGet.mockResolvedValue({
    error: { error: { code, message: "ignored by the UI" } },
    response: new Response(null, { status }),
  });
}

async function renderScreen(ui: ReactElement = <MyWeekScreen onSwitchUser={jest.fn()} />): Promise<void> {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } });
  await render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

describe("MyWeekScreen", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  afterEach(() => {
    // Here, not in the test: a failed assertion must not leave fake timers or the AppState spy for later tests.
    jest.useRealTimers();
    jest.restoreAllMocks();
  });

  it("shows each of my shifts with its day, hours and station", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    await renderScreen();

    // Assert
    expect(await screen.findByText("Monday")).toBeTruthy();
    expect(screen.getByText("Lunch 11:00–16:00 · Kitchen")).toBeTruthy();
    expect(screen.getByText("Thursday")).toBeTruthy();
    expect(screen.getByText("Dinner 17:00–23:00 · Kitchen")).toBeTruthy();
  });

  it("asks the API for the current week's schedule of the signed-in worker", async () => {
    // Arrange
    answerWith(200, makeSchedule());

    // Act
    await renderScreen();

    // Assert
    await screen.findByText("Monday");
    expect(mockGet).toHaveBeenCalledWith(
      "/me/schedule/{week_start}",
      expect.objectContaining({
        params: { path: { week_start: expect.stringMatching(/^\d{4}-\d{2}-\d{2}$/) } },
      }),
    );
  });

  it("says there are no shifts when the schedule exists but I am not on it", async () => {
    // Arrange
    answerWith(200, makeSchedule({ assignments: [] }));

    // Act
    await renderScreen();

    // Assert
    expect(await screen.findByText("No shifts for you this week.")).toBeTruthy();
  });

  it("says there is no schedule yet when the manager has not generated one", async () => {
    // Arrange
    answerWithError(404, "not_found");

    // Act
    await renderScreen();

    // Assert
    expect(await screen.findByText("No schedule for this week yet.")).toBeTruthy();
  });

  it("shows a loading state while the schedule is on its way", async () => {
    // Arrange
    mockGet.mockReturnValue(new Promise(() => {}));

    // Act
    await renderScreen();

    // Assert
    expect(screen.getByLabelText("Loading your week")).toBeTruthy();
  });

  it("shows a message from the error code, never the server's text, and retries on request", async () => {
    // Arrange
    answerWithError(500, "internal_error");
    await renderScreen();
    expect(await screen.findByText("Something went wrong on our side.")).toBeTruthy();
    answerWith(200, makeSchedule());

    // Act
    await fireEvent.press(screen.getByRole("button", { name: "Try again" }));

    // Assert
    expect(await screen.findByText("Monday")).toBeTruthy();
    expect(screen.queryByText("ignored by the UI")).toBeNull();
  });

  it("lets me switch user", async () => {
    // Arrange
    answerWith(200, makeSchedule());
    const onSwitchUser = jest.fn();
    await renderScreen(<MyWeekScreen onSwitchUser={onSwitchUser} />);
    await screen.findByText("Monday");

    // Act
    await fireEvent.press(screen.getByRole("button", { name: "Switch user" }));

    // Assert
    await waitFor(() => expect(onSwitchUser).toHaveBeenCalledTimes(1));
  });

  it("moves to the new week when the app comes back to the foreground after Monday starts", async () => {
    // Arrange: opened on a Sunday, left in the background overnight.
    jest.useFakeTimers({ now: new Date("2026-07-12T12:00:00Z"), doNotFake: ["nextTick", "setImmediate"] });
    let onChange: (state: AppStateStatus) => void = () => {};
    jest.spyOn(AppState, "addEventListener").mockImplementation((_type, listener) => {
      onChange = listener;
      return { remove: jest.fn() };
    });
    answerWith(200, makeSchedule());
    await renderScreen();
    await screen.findByText("Monday");

    // Act
    jest.setSystemTime(new Date("2026-07-13T08:00:00Z"));
    await act(async () => onChange("active"));

    // Assert
    expect(mockGet.mock.calls[0]?.[1]).toMatchObject({ params: { path: { week_start: "2026-07-06" } } });
    await waitFor(() =>
      expect(mockGet.mock.calls.at(-1)?.[1]).toMatchObject({
        params: { path: { week_start: "2026-07-13" } },
      }),
    );
  });
});
