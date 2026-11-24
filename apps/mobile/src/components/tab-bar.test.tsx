import { fireEvent, render, screen } from "@testing-library/react-native";

import { TabBar } from "./tab-bar";

describe("TabBar", () => {
  it("shows both tabs with their label and marks the current one", async () => {
    // Act
    await render(<TabBar current="my_week" onChange={jest.fn()} />);

    // Assert
    expect(screen.getByRole("tab", { name: "My assignments" }).props.accessibilityState).toMatchObject({
      selected: true,
    });
    expect(screen.getByRole("tab", { name: "Availability" }).props.accessibilityState).toMatchObject({
      selected: false,
    });
  });

  it("tells the app which tab I picked", async () => {
    // Arrange
    const onChange = jest.fn();
    await render(<TabBar current="availability" onChange={onChange} />);

    // Act
    await fireEvent.press(screen.getByRole("tab", { name: "My assignments" }));

    // Assert
    expect(onChange).toHaveBeenCalledWith("my_week");
  });
});
