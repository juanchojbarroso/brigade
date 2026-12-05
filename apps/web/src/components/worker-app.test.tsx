import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { WORKER_APP_EXPO_GO_URL, WORKER_APP_WEB_URL } from "@/lib/config";

import { WorkerApp } from "./worker-app";

// Stand-in QR: an SVG that carries the text it encodes, so the test can read what each code opens.
vi.mock("qrcode", () => ({
  default: { toString: async (text: string) => `<svg data-encodes="${text}"></svg>` },
}));

function encodedText(image: HTMLElement): string {
  const src = decodeURIComponent(image.getAttribute("src") ?? "");
  return /data-encodes="([^"]*)"/.exec(src)?.[1] ?? "";
}

describe("WorkerApp", () => {
  it("links to the worker app on the web, so a manager can open it in one click", async () => {
    // Act
    render(await WorkerApp());

    // Assert
    const link = screen.getByRole("link", { name: "mobile.brigade.juanchojbarroso.com" });
    expect(link.getAttribute("href")).toBe(WORKER_APP_WEB_URL);
  });

  it("shows a QR code that opens the web version, so a reviewer can try it on a phone's browser", async () => {
    // Act
    render(await WorkerApp());

    // Assert
    const qr = screen.getByRole("img", { name: "QR code that opens the worker app in a phone's browser" });
    expect(encodedText(qr)).toBe(WORKER_APP_WEB_URL);
  });

  it("shows a QR code that opens the latest update in Expo Go, so a reviewer can try it natively", async () => {
    // Act
    render(await WorkerApp());

    // Assert
    const qr = screen.getByRole("img", { name: "QR code that opens the worker app in Expo Go" });
    expect(encodedText(qr)).toBe(WORKER_APP_EXPO_GO_URL);
  });
});
