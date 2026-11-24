import { Feather } from "@expo/vector-icons";
import type { ReactElement } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, MIN_TOUCH_TARGET, SPACING, usePalette } from "@/lib/theme";

export type Tab = "availability" | "my_week" | "profile";

const TABS: { tab: Tab; label: string; icon: "sliders" | "calendar" | "user" }[] = [
  { tab: "availability", label: "Availability", icon: "sliders" },
  { tab: "my_week", label: "My assignments", icon: "calendar" },
  { tab: "profile", label: "Profile", icon: "user" },
];

/** Bottom tabs: icon and label always visible, the active one inverted (DESIGN.md → Navigation). */
export function TabBar({ current, onChange }: { current: Tab; onChange: (tab: Tab) => void }): ReactElement {
  const palette = usePalette();
  return (
    <View accessibilityRole="tablist" style={[styles.bar, { borderColor: palette.border }]}>
      {TABS.map(({ tab, label, icon }) => {
        const isActive = tab === current;
        const foreground = isActive ? palette.primaryForeground : palette.foreground;
        return (
          <Pressable
            key={tab}
            accessibilityRole="tab"
            accessibilityLabel={label}
            accessibilityState={{ selected: isActive }}
            onPress={() => onChange(tab)}
            style={[styles.tab, { backgroundColor: isActive ? palette.primary : palette.background }]}
          >
            <Feather name={icon} size={FONT_SIZES.body} color={foreground} />
            <Text style={[styles.label, { color: foreground }]}>{label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  bar: { flexDirection: "row", borderTopWidth: BORDER_WIDTH },
  tab: {
    flex: 1,
    minHeight: MIN_TOUCH_TARGET,
    alignItems: "center",
    justifyContent: "center",
    gap: SPACING.half,
    paddingVertical: SPACING.unit,
  },
  label: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.small,
    fontWeight: "500",
    textTransform: "uppercase",
  },
});
