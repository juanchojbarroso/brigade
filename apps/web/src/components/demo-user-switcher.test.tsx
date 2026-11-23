import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DemoUserSwitcher } from "./demo-user-switcher";

const mockGet = vi.hoisted(() => vi.fn());
const mockSelectDemoUser = vi.hoisted(() => vi.fn());
const mockReadDemoToken = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));
vi.mock("@/lib/actions", () => ({ selectDemoUser: mockSelectDemoUser }));
vi.mock("@/lib/demo-token", () => ({ readDemoToken: mockReadDemoToken }));

const DEMO_USERS = [
  { name: "Ana Ruiz", role: "manager", restaurant_name: "Mercado Lunch Bar", demo_token: "token-ana" },
  { name: "Diego Romero", role: "worker", restaurant_name: "Noche Bistro", demo_token: "token-diego" },
];

describe("DemoUserSwitcher", () => {
  beforeEach(() => {
    mockGet.mockReset();
    mockSelectDemoUser.mockReset();
    mockReadDemoToken.mockReset();
  });

  it("submits the picked user's token, so later requests are made as that user", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { data: DEMO_USERS, count: 2 }, response: new Response() });
    render(await DemoUserSwitcher());
    const user = userEvent.setup();
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Demo user" }),
      "Diego Romero · worker · Noche Bistro",
    );

    // Act
    await user.click(screen.getByRole("button", { name: "Switch" }));

    // Assert
    expect(mockSelectDemoUser).toHaveBeenCalledOnce();
    expect((mockSelectDemoUser.mock.lastCall?.[0] as FormData | undefined)?.get("token")).toBe("token-diego");
  });

  it("preselects the user whose token is in the cookie, so the switcher shows who you are", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { data: DEMO_USERS, count: 2 }, response: new Response() });
    mockReadDemoToken.mockResolvedValue("token-ana");

    // Act
    render(await DemoUserSwitcher());

    // Assert
    expect(screen.getByRole<HTMLSelectElement>("combobox", { name: "Demo user" }).value).toBe("token-ana");
  });

  it("shows the current user's restaurant name in the top bar, so you always see which restaurant you are in", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { data: DEMO_USERS, count: 2 }, response: new Response() });
    mockReadDemoToken.mockResolvedValue("token-ana");

    // Act
    const { container } = render(await DemoUserSwitcher());

    // Assert
    expect(container.querySelector("span")?.textContent).toBe("Mercado Lunch Bar");
  });

  it("preselects nobody when the cookie holds a token the API no longer knows, so it never shows the wrong user", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { data: DEMO_USERS, count: 2 }, response: new Response() });
    mockReadDemoToken.mockResolvedValue("token-from-before-a-reseed");

    // Act
    const { container } = render(await DemoUserSwitcher());

    // Assert
    expect(screen.getByRole<HTMLSelectElement>("combobox", { name: "Demo user" }).value).toBe("");
    expect(container.querySelector("span")).toBeNull();
  });

  it("renders nothing when the API has DEMO_MODE off, so a non-demo deploy shows no switcher", async () => {
    // Arrange
    mockGet.mockResolvedValue({
      error: { error: { code: "not_found", message: "Not found" } },
      response: new Response(null, { status: 404 }),
    });

    // Act
    const element = await DemoUserSwitcher();

    // Assert
    expect(element).toBeNull();
  });
});
