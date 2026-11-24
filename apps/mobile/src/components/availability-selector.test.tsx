import { fireEvent, render, screen } from "@testing-library/react-native";

import { AvailabilitySelector } from "./availability-selector";

describe("AvailabilitySelector", () => {
  it("offers the three answers and marks the current one", async () => {
    // Act
    await render(<AvailabilitySelector slotLabel="Monday Lunch" value="available" onChange={jest.fn()} />);

    // Assert
    expect(screen.getAllByRole("radio")).toHaveLength(3);
    expect(
      screen.getByRole("radio", { name: "Monday Lunch, Available" }).props.accessibilityState,
    ).toMatchObject({ checked: true });
    expect(
      screen.getByRole("radio", { name: "Monday Lunch, Preferred" }).props.accessibilityState,
    ).toMatchObject({ checked: false });
    expect(
      screen.getByRole("radio", { name: "Monday Lunch, Unavailable" }).props.accessibilityState,
    ).toMatchObject({ checked: false });
  });

  it.each([
    ["Preferred", "preferred"],
    ["Unavailable", "unavailable"],
  ])("reports the answer I tap: %s", async (label, value) => {
    // Arrange
    const onChange = jest.fn();
    await render(<AvailabilitySelector slotLabel="Monday Lunch" value="available" onChange={onChange} />);

    // Act
    await fireEvent.press(screen.getByRole("radio", { name: `Monday Lunch, ${label}` }));

    // Assert
    expect(onChange).toHaveBeenCalledWith(value);
  });
});
