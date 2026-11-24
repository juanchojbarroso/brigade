import type { ReactElement } from "react";
import { StyleSheet, Text, View } from "react-native";

import { AppButton } from "@/components/app-button";
import { type ErrorCode, USER_MESSAGES } from "@/lib/errors";
import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, SPACING, usePalette } from "@/lib/theme";

/** An error as the person should read it: the message of its code (never the server's text), and a way to retry. */
export function ErrorState({ code, onRetry }: { code: ErrorCode; onRetry: () => void }): ReactElement {
  const palette = usePalette();
  return (
    <View accessibilityRole="alert" style={[styles.box, { borderColor: palette.destructive }]}>
      <Text style={[styles.message, { color: palette.destructive }]}>{USER_MESSAGES[code]}</Text>
      <AppButton label="Try again" onPress={onRetry} />
    </View>
  );
}

const styles = StyleSheet.create({
  box: { gap: SPACING.unit, padding: SPACING.double, borderLeftWidth: BORDER_WIDTH * 2 },
  message: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body, fontWeight: "600" },
});
