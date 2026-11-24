import { formatWeekStart } from "@brigade/api-client";
import type { ReactElement } from "react";
import { StyleSheet, Text, View } from "react-native";

import { AppButton } from "@/components/app-button";
import { FONT_FAMILY, FONT_SIZES, SPACING, usePalette } from "@/lib/theme";

type WeekNavProps = {
  weekStart: string;
  isCurrentWeek: boolean;
  onPrevious: () => void;
  onNext: () => void;
  onThisWeek: () => void;
};

/** Which week is shown, and the way to move between weeks. Controlled: the week lives in the app shell. */
export function WeekNav({
  weekStart,
  isCurrentWeek,
  onPrevious,
  onNext,
  onThisWeek,
}: WeekNavProps): ReactElement {
  const palette = usePalette();
  return (
    <View accessibilityLabel="Week" style={styles.nav}>
      <Text style={[styles.week, { color: palette.foreground }]}>Week of {formatWeekStart(weekStart)}</Text>
      <View style={styles.buttons}>
        <AppButton label="Previous week" icon="chevron-left" onPress={onPrevious} />
        <AppButton label="Next week" icon="chevron-right" onPress={onNext} />
        {!isCurrentWeek && <AppButton label="This week" onPress={onThisWeek} />}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  nav: { gap: SPACING.unit },
  week: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body, fontWeight: "700" },
  buttons: { flexDirection: "row", flexWrap: "wrap", gap: SPACING.unit },
});
