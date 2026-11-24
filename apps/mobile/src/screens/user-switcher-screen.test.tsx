import type { DemoUserPublic } from "@brigade/api-client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";

import { UserSwitcherScreen } from "./user-switcher-screen";

const mockGet = jest.fn();
const mockSaveToken = jest.fn();
jest.mock("@/lib/api/client", () => ({ apiClient: { GET: (...args: unknown[]) => mockGet(...args) } }));
jest.mock("@/lib/session", () => ({ saveToken: (token: string) => mockSaveToken(token) }));

const USERS: DemoUserPublic[] = [
  { name: "Ana Ruiz", role: "manager", restaurant_name: "Mercado Lunch Bar", demo_token: "token-manager" },
  { name: "Luis Gómez", role: "worker", restaurant_name: "Mercado Lunch Bar", demo_token: "token-luis" },
  { name: "Marta Vidal", role: "worker", restaurant_name: "Noche Bistro", demo_token: "token-marta" },
];

async function renderScreen(onPicked = jest.fn()): Promise<jest.Mock> {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } });
  await render(
    <QueryClientProvider client={client}>
      <UserSwitcherScreen onPicked={onPicked} />
    </QueryClientProvider>,
  );
  return onPicked;
}

describe("UserSwitcherScreen", () => {
  beforeEach(() => {
    mockGet.mockReset();
    mockSaveToken.mockReset();
  });

  it("lists the workers with their restaurant, and not the managers", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      data: { data: USERS, count: 3 },
      response: new Response(null, { status: 200 }),
    });

    // Act
    await renderScreen();

    // Assert
    expect(await screen.findByText("Luis Gómez")).toBeTruthy();
    expect(screen.getByText("Marta Vidal")).toBeTruthy();
    expect(screen.getAllByText("Mercado Lunch Bar")).toHaveLength(1);
    expect(screen.queryByText("Ana Ruiz")).toBeNull();
  });

  it("saves the picked worker's token and tells the app", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      data: { data: USERS, count: 3 },
      response: new Response(null, { status: 200 }),
    });
    const onPicked = await renderScreen();
    await fireEvent.press(await screen.findByRole("button", { name: "Luis Gómez, Mercado Lunch Bar" }));

    // Act
    await waitFor(() => expect(onPicked).toHaveBeenCalledTimes(1));

    // Assert
    expect(mockSaveToken).toHaveBeenCalledWith("token-luis");
  });

  it("explains that the API has demo mode off when it offers no users", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      error: { error: { code: "not_found", message: "ignored" } },
      response: new Response(null, { status: 404 }),
    });

    // Act
    await renderScreen();

    // Assert
    expect(
      await screen.findByText("This API has no demo users. Ask for demo mode to be turned on."),
    ).toBeTruthy();
  });

  it("shows a message from the error code and lets me retry when the API cannot be reached", async () => {
    // Arrange
    mockGet.mockRejectedValue(new TypeError("Network request failed"));
    await renderScreen();
    expect(await screen.findByText("Can't reach the API. Check that it is running.")).toBeTruthy();
    mockGet.mockResolvedValue({
      data: { data: USERS, count: 3 },
      response: new Response(null, { status: 200 }),
    });

    // Act
    await fireEvent.press(screen.getByRole("button", { name: "Try again" }));

    // Assert
    expect(await screen.findByText("Luis Gómez")).toBeTruthy();
  });
});
