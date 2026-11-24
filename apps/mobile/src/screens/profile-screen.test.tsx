import type { MyProfilePublic } from "@brigade/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { ProfileScreen } from "./profile-screen";

const mockGet = jest.fn();
jest.mock("@/lib/api/client", () => ({ apiClient: { GET: (...args: unknown[]) => mockGet(...args) } }));

const LUIS: MyProfilePublic = {
  name: "Luis Gómez",
  restaurant_name: "Mercado Lunch Bar",
  station: "kitchen",
  weekly_limit: 5,
};

async function renderScreen(onSwitchUser: () => void = jest.fn()): Promise<void> {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } });
  await render(
    <QueryClientProvider client={client}>
      <ProfileScreen onSwitchUser={onSwitchUser} />
    </QueryClientProvider>,
  );
}

describe("ProfileScreen", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("shows my name, restaurant, station and weekly limit", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: LUIS, response: new Response(null, { status: 200 }) });

    // Act
    await renderScreen();

    // Assert
    expect(await screen.findByText("Luis Gómez")).toBeTruthy();
    expect(screen.getByText("Mercado Lunch Bar")).toBeTruthy();
    expect(screen.getByText("Kitchen")).toBeTruthy();
    expect(screen.getByText("5 shifts a week")).toBeTruthy();
  });

  it("asks the API for my own profile only", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: LUIS, response: new Response(null, { status: 200 }) });

    // Act
    await renderScreen();

    // Assert
    await screen.findByText("Luis Gómez");
    expect(mockGet).toHaveBeenCalledTimes(1);
    expect(mockGet.mock.calls[0]?.[0]).toBe("/me/profile");
  });

  it("shows the error state with a retry when the API refuses the profile", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      error: { error: { code: "forbidden", message: "ignored by the UI" } },
      response: new Response(null, { status: 403 }),
    });

    // Act
    await renderScreen();

    // Assert
    expect(await screen.findByRole("button", { name: /try again/i })).toBeTruthy();
    expect(screen.queryByText("Luis Gómez")).toBeNull();
  });

  it("signs me out when I press switch user", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: LUIS, response: new Response(null, { status: 200 }) });
    const onSwitchUser = jest.fn();
    await renderScreen(onSwitchUser);

    // Act
    await fireEvent.press(await screen.findByRole("button", { name: "Switch user" }));

    // Assert
    await waitFor(() => expect(onSwitchUser).toHaveBeenCalledTimes(1));
  });
});
