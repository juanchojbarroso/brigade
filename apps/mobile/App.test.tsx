import { fireEvent, render, screen, waitFor } from "@testing-library/react-native";
import App from "./App";

const mockReadToken = jest.fn();
const mockClearToken = jest.fn();
jest.mock("@/lib/session", () => ({
  readToken: () => mockReadToken(),
  clearToken: () => mockClearToken(),
  saveToken: jest.fn(),
}));
jest.mock("@/screens/availability-screen", () => {
  const { Text: T } = jest.requireActual("react-native");
  return { AvailabilityScreen: () => <T>availability screen</T> };
});
jest.mock("@/screens/user-switcher-screen", () => {
  const { Pressable, Text: T } = jest.requireActual("react-native");
  return {
    UserSwitcherScreen: ({ onPicked }: { onPicked: () => void }) => (
      <Pressable accessibilityRole="button" accessibilityLabel="Pick a worker" onPress={onPicked}>
        <T>user switcher screen</T>
      </Pressable>
    ),
  };
});
jest.mock("@/screens/my-week-screen", () => {
  const { Pressable, Text: T, View } = jest.requireActual("react-native");
  return {
    MyWeekScreen: ({
      weekOffset,
      onWeekOffsetChange,
    }: {
      weekOffset: number;
      onWeekOffsetChange: (weekOffset: number) => void;
    }) => (
      <View>
        <T>{`my week screen, ${weekOffset} weeks from now`}</T>
        <Pressable
          accessibilityRole="button"
          accessibilityLabel="Next week"
          onPress={() => onWeekOffsetChange(weekOffset + 1)}
        >
          <T>next</T>
        </Pressable>
      </View>
    ),
  };
});
jest.mock("@/screens/profile-screen", () => {
  const { Pressable, Text: T } = jest.requireActual("react-native");
  return {
    ProfileScreen: ({ onSwitchUser }: { onSwitchUser: () => void }) => (
      <Pressable accessibilityRole="button" accessibilityLabel="Switch user" onPress={onSwitchUser}>
        <T>profile screen</T>
      </Pressable>
    ),
  };
});

describe("App", () => {
  beforeEach(() => {
    mockReadToken.mockReset();
    mockClearToken.mockReset();
  });

  it("asks who I am when no worker is picked", async () => {
    // Arrange
    mockReadToken.mockResolvedValue(undefined);

    // Act
    await render(<App />);

    // Assert
    expect(await screen.findByText("user switcher screen")).toBeTruthy();
  });

  it("opens on the availability tab once a worker is picked, and moves between the tabs", async () => {
    // Arrange
    mockReadToken.mockResolvedValue("token");
    await render(<App />);
    expect(await screen.findByText("availability screen")).toBeTruthy();

    // Act
    await fireEvent.press(screen.getByRole("tab", { name: "My assignments" }));

    // Assert
    expect(screen.getByText("my week screen, 0 weeks from now")).toBeTruthy();
    expect(screen.queryByText("availability screen")).toBeNull();
  });

  it("opens my profile from the Profile tab", async () => {
    // Arrange
    mockReadToken.mockResolvedValue("token");
    await render(<App />);
    await screen.findByText("availability screen");

    // Act
    await fireEvent.press(screen.getByRole("tab", { name: "Profile" }));

    // Assert
    expect(screen.getByText("profile screen")).toBeTruthy();
    expect(screen.queryByText("availability screen")).toBeNull();
  });

  it("starts the next worker on the availability tab after I switch user from my profile", async () => {
    // Arrange
    mockReadToken.mockResolvedValue("token");
    await render(<App />);
    await fireEvent.press(await screen.findByRole("tab", { name: "Profile" }));
    await fireEvent.press(screen.getByRole("button", { name: "Switch user" }));
    await fireEvent.press(await screen.findByRole("button", { name: "Pick a worker" }));

    // Act
    const tab = await screen.findByText("availability screen");

    // Assert
    expect(tab).toBeTruthy();
    await waitFor(() => expect(mockClearToken).toHaveBeenCalledTimes(1));
  });

  it("keeps the week I chose when I move between tabs", async () => {
    // Arrange
    mockReadToken.mockResolvedValue("token");
    await render(<App />);
    await fireEvent.press(await screen.findByRole("tab", { name: "My assignments" }));
    await fireEvent.press(screen.getByRole("button", { name: "Next week" }));

    // Act
    await fireEvent.press(screen.getByRole("tab", { name: "Profile" }));
    await fireEvent.press(screen.getByRole("tab", { name: "My assignments" }));

    // Assert
    expect(screen.getByText("my week screen, 1 weeks from now")).toBeTruthy();
  });

  it("starts the next worker on the current week after I switch user", async () => {
    // Arrange
    mockReadToken.mockResolvedValue("token");
    await render(<App />);
    await fireEvent.press(await screen.findByRole("tab", { name: "My assignments" }));
    await fireEvent.press(screen.getByRole("button", { name: "Next week" }));
    await fireEvent.press(screen.getByRole("tab", { name: "Profile" }));
    await fireEvent.press(screen.getByRole("button", { name: "Switch user" }));
    await fireEvent.press(await screen.findByRole("button", { name: "Pick a worker" }));

    // Act
    await fireEvent.press(await screen.findByRole("tab", { name: "My assignments" }));

    // Assert
    expect(screen.getByText("my week screen, 0 weeks from now")).toBeTruthy();
  });
});
