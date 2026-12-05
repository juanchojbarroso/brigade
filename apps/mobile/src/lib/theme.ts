import { useColorScheme } from "react-native";

// Values from DESIGN.md (brutalist: hard borders, no radius). One place, so components hold no literal values.
export const COLORS = {
  light: {
    background: "#FFFFFF",
    foreground: "#111111",
    border: "#111111",
    muted: "#EBEBEB",
    mutedForeground: "#595959",
    primary: "#111111",
    primaryForeground: "#FFFFFF",
    destructive: "#CC0000",
  },
  dark: {
    background: "#111111",
    foreground: "#FFFFFF",
    border: "#FFFFFF",
    muted: "#262626",
    mutedForeground: "#A6A6A6",
    primary: "#FFFFFF",
    primaryForeground: "#111111",
    destructive: "#FF5C5C",
  },
} as const;

export const SPACING = { half: 4, unit: 8, double: 16, triple: 24 } as const;
export const FONT_SIZES = { small: 14, body: 16, heading: 24 } as const;
export const BORDER_WIDTH = 2;
export const MIN_TOUCH_TARGET = 44; // pt (iOS HIG)
export const WEB_MAX_WIDTH = 480; // px: the web build shows the app at phone width
export const FONT_FAMILY = "monospace";

export type Palette = (typeof COLORS)[keyof typeof COLORS];

export function usePalette(): Palette {
  return useColorScheme() === "dark" ? COLORS.dark : COLORS.light;
}
