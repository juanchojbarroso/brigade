import type { MyAvailabilityPublic } from "@brigade/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { AvailabilityScreen } from "./availability-screen";

const mockGet = jest.fn();
const mockPut = jest.fn();
jest.mock("@/lib/api/client", () => ({
  apiClient: {
    GET: (...args: unknown[]) => mockGet(...args),
    PUT: (...args: unknown[]) => mockPut(...args),
  },
}));

const LUNCH = { id: 1, name: "lunch", start_hour: 11, end_hour: 16 };
const DINNER = { id: 2, name: "dinner", start_hour: 17, end_hour: 23 };
const WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"] as const;

function makeAvailability(
  overrides: Record<string, "preferred" | "available" | "unavailable"> = {},
): MyAvailabilityPublic {
  return {
    shifts: [LUNCH, DINNER],
    slots: WEEKDAYS.flatMap((weekday) =>
      [LUNCH, DINNER].map((shift) => ({
        weekday,
        shift_id: shift.id,
        status: overrides[`${weekday}/${shift.id}`] ?? "unavailable",
      })),
    ),
  };
}

function answerGet(data: MyAvailabilityPublic): void {
  mockGet.mockResolvedValue({ data, response: new Response(null, { status: 200 }) });
}

async function renderScreen(onSwitchUser: () => void = jest.fn()): Promise<void> {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false, gcTime: 0 }, mutations: { gcTime: 0 } },
  });
  await render(
    <QueryClientProvider client={client}>
      <AvailabilityScreen onSwitchUser={onSwitchUser} />
    </QueryClientProvider>,
  );
}

function option(day: string, shift: string, status: string): ReturnType<typeof screen.getByRole> {
  return screen.getByRole("radio", { name: `${day} ${shift}, ${status}` });
}

describe("AvailabilityScreen", () => {
  beforeEach(() => {
    mockGet.mockReset();
    mockPut.mockReset();
  });

  it("shows the answer I already gave for each slot", async () => {
    // Arrange
    answerGet(makeAvailability({ "monday/1": "preferred", "monday/2": "available" }));

    // Act
    await renderScreen();

    // Assert
    expect(
      (await screen.findByRole("radio", { name: "Monday Lunch, Preferred" })).props.accessibilityState,
    ).toMatchObject({ checked: true });
    expect(option("Monday", "Dinner", "Available").props.accessibilityState).toMatchObject({ checked: true });
    expect(option("Monday", "Dinner", "Preferred").props.accessibilityState).toMatchObject({
      checked: false,
    });
    expect(option("Tuesday", "Lunch", "Unavailable").props.accessibilityState).toMatchObject({
      checked: true,
    });
  });

  it("changes a slot's answer when I tap another option, without saving yet", async () => {
    // Arrange
    answerGet(makeAvailability());
    await renderScreen();
    await screen.findByRole("radio", { name: "Monday Lunch, Preferred" });

    // Act
    await fireEvent.press(option("Monday", "Lunch", "Available"));

    // Assert
    expect(option("Monday", "Lunch", "Available").props.accessibilityState).toMatchObject({ checked: true });
    expect(mockPut).not.toHaveBeenCalled();
  });

  it("sends my whole week to the API when I save", async () => {
    // Arrange
    answerGet(makeAvailability({ "friday/2": "available" }));
    mockPut.mockResolvedValue({ data: makeAvailability(), response: new Response(null, { status: 200 }) });
    await renderScreen();
    await screen.findByRole("radio", { name: "Monday Lunch, Preferred" });
    await fireEvent.press(option("Monday", "Lunch", "Preferred"));
    await fireEvent.press(option("Friday", "Dinner", "Unavailable"));

    // Act
    await fireEvent.press(screen.getByRole("button", { name: "Save availability" }));

    // Assert
    expect(await screen.findByText("Availability saved.")).toBeTruthy();
    expect(mockPut).toHaveBeenCalledTimes(1);
    const [path, init] = mockPut.mock.calls[0] as [
      string,
      { body: { slots: { weekday: string; shift_id: number; status: string }[] } },
    ];
    expect(path).toBe("/me/availability");
    expect(init.body.slots).toHaveLength(14);
    expect(init.body.slots).toContainEqual({ weekday: "monday", shift_id: 1, status: "preferred" });
    expect(init.body.slots).toContainEqual({ weekday: "friday", shift_id: 2, status: "unavailable" });
    expect(init.body.slots).toContainEqual({ weekday: "tuesday", shift_id: 1, status: "unavailable" });
    expect(Object.keys(init.body)).toEqual(["slots"]);
  });

  it("shows a message from the error code when saving fails, and keeps my changes", async () => {
    // Arrange
    answerGet(makeAvailability());
    mockPut.mockResolvedValue({
      error: { error: { code: "internal_error", message: "ignored by the UI" } },
      response: new Response(null, { status: 500 }),
    });
    await renderScreen();
    await screen.findByRole("radio", { name: "Monday Lunch, Preferred" });
    await fireEvent.press(option("Monday", "Lunch", "Preferred"));

    // Act
    await fireEvent.press(screen.getByRole("button", { name: "Save availability" }));

    // Assert
    expect(await screen.findByText("Something went wrong on our side.")).toBeTruthy();
    expect(screen.queryByText("ignored by the UI")).toBeNull();
    expect(option("Monday", "Lunch", "Preferred").props.accessibilityState).toMatchObject({ checked: true });
  });

  it("disables Save while the request is on its way, so a second tap sends nothing", async () => {
    // Arrange
    answerGet(makeAvailability());
    let finishSave: (answer: unknown) => void = () => {};
    mockPut.mockReturnValue(new Promise((resolve) => (finishSave = resolve)));
    await renderScreen();
    await fireEvent.press(await screen.findByRole("button", { name: "Save availability" }));

    await waitFor(() =>
      expect(
        screen.getByRole("button", { name: "Save availability" }).props.accessibilityState,
      ).toMatchObject({
        disabled: true,
      }),
    );

    // Act
    await fireEvent.press(screen.getByRole("button", { name: "Save availability" }));

    // Assert
    expect(mockPut).toHaveBeenCalledTimes(1);
    // Let the request end, so no pending request outlives the test.
    await act(async () =>
      finishSave({ data: makeAvailability(), response: new Response(null, { status: 200 }) }),
    );
  });

  it("lets me switch user from this screen", async () => {
    // Arrange
    answerGet(makeAvailability());
    const onSwitchUser = jest.fn();
    await renderScreen(onSwitchUser);

    // Act
    await fireEvent.press(await screen.findByRole("button", { name: "Switch user" }));

    // Assert
    expect(onSwitchUser).toHaveBeenCalledTimes(1);
  });

  it("shows a loading state while my availability is on its way", async () => {
    // Arrange
    mockGet.mockReturnValue(new Promise(() => {}));

    // Act
    await renderScreen();

    // Assert
    expect(screen.getByLabelText("Loading your availability")).toBeTruthy();
  });

  it("shows a message from the error code and lets me retry when it cannot be loaded", async () => {
    // Arrange
    mockGet.mockRejectedValue(new TypeError("Network request failed"));
    await renderScreen();
    const retry = await screen.findByRole("button", { name: "Try again" });
    answerGet(makeAvailability());

    // Act
    await fireEvent.press(retry);

    // Assert
    expect(await screen.findByRole("radio", { name: "Monday Lunch, Preferred" })).toBeTruthy();
  });
});
