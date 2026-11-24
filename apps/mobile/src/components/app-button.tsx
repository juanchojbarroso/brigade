import type { ReactElement } from "react";
import { Pressable, StyleSheet, Text } from "react-native";

import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, MIN_TOUCH_TARGET, SPACING, usePalette } from "@/lib/theme";

type AppButtonProps = { label: string; onPress: () => void; isDisabled?: boolean };

export function AppButton({ label, onPress, isDisabled = false }: AppButtonProps): ReactElement {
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
      {({ pressed }) => (
        <Text style={[styles.label, { color: pressed ? palette.primaryForeground : palette.foreground }]}>
          {label}
        </Text>
      )}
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
  label: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.small,
    fontWeight: "500",
    textTransform: "uppercase",
  },
});
