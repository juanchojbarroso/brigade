import { Feather } from "@expo/vector-icons";
import type { ReactElement } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, MIN_TOUCH_TARGET, SPACING, usePalette } from "@/lib/theme";

type AppButtonProps = {
  label: string;
  onPress: () => void;
  isDisabled?: boolean;
  icon?: "chevron-left" | "chevron-right"; // decorative: the label already says what the button does
};

export function AppButton({ label, onPress, isDisabled = false, icon }: AppButtonProps): ReactElement {
  const palette = usePalette();
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: isDisabled }}
      disabled={isDisabled}
      onPress={onPress}
      style={({ pressed }) => [
        styles.button,
        {
          borderColor: palette.border,
          backgroundColor: pressed ? palette.primary : palette.background,
          opacity: isDisabled ? 0.5 : 1,
        },
      ]}
    >
      {({ pressed }) => {
        const color = pressed ? palette.primaryForeground : palette.foreground;
        return (
          <View style={styles.content}>
            {icon === "chevron-left" && <Feather name={icon} size={FONT_SIZES.small} color={color} />}
            <Text style={[styles.label, { color }]}>{label}</Text>
            {icon === "chevron-right" && <Feather name={icon} size={FONT_SIZES.small} color={color} />}
          </View>
        );
      }}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: MIN_TOUCH_TARGET,
    minWidth: MIN_TOUCH_TARGET,
    justifyContent: "center",
    paddingHorizontal: SPACING.double,
    borderWidth: BORDER_WIDTH,
  },
  content: { flexDirection: "row", alignItems: "center", gap: SPACING.half },
  label: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.small,
    fontWeight: "500",
    textTransform: "uppercase",
  },
});
