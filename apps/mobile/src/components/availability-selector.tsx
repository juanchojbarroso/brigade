import type { Availability } from "@brigade/api-client";
import { Feather } from "@expo/vector-icons";
import type { ReactElement } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";

import { AVAILABILITY_LABELS, AVAILABILITY_OPTIONS } from "@/lib/labels";
import {
  BORDER_WIDTH,
  FONT_FAMILY,
  FONT_SIZES,
  MIN_TOUCH_TARGET,
  type Palette,
  SPACING,
  usePalette,
} from "@/lib/theme";

// Icon and label always show, so no state is told by colour alone (DESIGN.md → Availability).
const ICONS: Record<Availability, "star" | "check" | "x"> = {
  preferred: "star",
  available: "check",
  unavailable: "x",
};

type AvailabilitySelectorProps = {
  /** Names the slot for screen readers, e.g. `Monday Lunch`. */
  slotLabel: string;
  value: Availability;
  onChange: (value: Availability) => void;
};

/** A square segmented control with the three answers, each at least 44 pt. */
export function AvailabilitySelector({
  slotLabel,
  value,
  onChange,
}: AvailabilitySelectorProps): ReactElement {
  const palette = usePalette();
  return (
    <View accessibilityRole="radiogroup" accessibilityLabel={slotLabel} style={styles.row}>
      {AVAILABILITY_OPTIONS.map((option) => {
        const isSelected = option === value;
        const { foreground, background } = optionColors(option, isSelected, palette);
        return (
          <Pressable
            key={option}
            accessibilityRole="radio"
            accessibilityLabel={`${slotLabel}, ${AVAILABILITY_LABELS[option]}`}
            accessibilityState={{ checked: isSelected }}
            onPress={() => onChange(option)}
            style={[styles.option, { borderColor: palette.border, backgroundColor: background }]}
          >
            <Feather name={ICONS[option]} size={FONT_SIZES.small} color={foreground} />
            <Text style={[styles.label, { color: foreground }]}>{AVAILABILITY_LABELS[option]}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

/** Selected: inverted. Unselected: `background`, except Unavailable, which is `muted` with `muted-foreground` text. */
function optionColors(
  option: Availability,
  isSelected: boolean,
  palette: Palette,
): { foreground: string; background: string } {
  if (isSelected) return { foreground: palette.primaryForeground, background: palette.primary };
  if (option === "unavailable") return { foreground: palette.mutedForeground, background: palette.muted };
  return { foreground: palette.foreground, background: palette.background };
}

const styles = StyleSheet.create({
  row: { flexDirection: "row" },
  option: {
    flex: 1,
    minHeight: MIN_TOUCH_TARGET,
    alignItems: "center",
    justifyContent: "center",
    gap: SPACING.half,
    borderWidth: BORDER_WIDTH,
    marginLeft: -BORDER_WIDTH, // neighbours share one border
  },
  label: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.small,
    fontWeight: "500",
    textTransform: "uppercase",
  },
});
