import { render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiHealth } from "./api-health";

const mockGet = vi.hoisted(() => vi.fn());
vi.mock("next/server", () => ({ connection: async () => {} }));
vi.mock("@/lib/api/client", () => ({ apiClient: { GET: mockGet } }));

describe("ApiHealth", () => {
  beforeEach(() => {
    mockGet.mockReset();
  });

  it("shows the status the API client returns, so the manager sees the API is up", async () => {
    // Arrange
    mockGet.mockResolvedValue({ data: { status: "ok" }, response: new Response() });

    // Act
    render(await ApiHealth());

    // Assert
    expect(screen.getByRole("status").textContent).toContain("ok");
    expect(mockGet).toHaveBeenCalledWith(
      "/health",
      expect.objectContaining({ cache: "no-store", signal: expect.any(AbortSignal) }),
    );
  });

  it.each([
    [
      "the API is unreachable",
      () => mockGet.mockRejectedValue(new TypeError("fetch failed")),
      "Can't reach the API",
    ],
    [
      "the API answers with an error",
      () => mockGet.mockResolvedValue({ error: {}, response: new Response(null, { status: 500 }) }),
      "The API answered with an error",
    ],
    [
      "the API is too slow",
      () => mockGet.mockRejectedValue(new DOMException("timed out", "TimeoutError")),
      "The API took too long to answer",
    ],
  ])(
    "shows an alert with a retry link when %s, instead of a blank page",
    async (_case, arrangeClient, message) => {
      // Arrange
      arrangeClient();

      // Act
      render(await ApiHealth());

      // Assert
      expect(screen.getByRole("alert").textContent).toContain(message);
      expect(screen.getByRole("link", { name: "Retry" }).getAttribute("href")).toBe("/");
      expect(screen.queryByRole("status")).toBeNull();
    },
  );

  it("re-throws an abort instead of showing it as an API failure, so a cancelled request stays silent", async () => {
    // Arrange
    mockGet.mockRejectedValue(new DOMException("aborted", "AbortError"));

    // Act / Assert
    await expect(ApiHealth()).rejects.toThrow("aborted");
  });
});
