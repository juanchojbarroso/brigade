import { describe, expect, it } from "vitest";

import { API_TIMEOUT_MS } from "@/lib/config";

import { maxDuration } from "./page";

describe("StatusPage", () => {
  it("lets Vercel run the page longer than the API timeout, so a cold API ends in our message, not a 504", () => {
    // Act
    const maxDurationMs = maxDuration * 1000;

    // Assert
    expect(API_TIMEOUT_MS).toBeLessThan(maxDurationMs);
  });
});
