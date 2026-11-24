import type { MySchedulePublic } from "@brigade/api-client";
import type { ReactElement } from "react";
import { StyleSheet, Text, View } from "react-native";

import { STATION_LABELS, WEEKDAYS, WEEKDAY_LABELS, toShiftLabel } from "@/lib/labels";
import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, SPACING, usePalette } from "@/lib/theme";

/** My shifts of the week, one block per day. Only arranges what the API returned. */
export function AssignmentList({ schedule }: { schedule: MySchedulePublic }): ReactElement {
  const palette = usePalette();
  const shiftsById = new Map(schedule.shifts.map((shift) => [shift.id, shift]));

  return (
    <View style={styles.list}>
      {WEEKDAYS.map((weekday) => {
        const shiftsThatDay = schedule.assignments.filter((assignment) => assignment.weekday === weekday);
        if (shiftsThatDay.length === 0) return null;
        return (
          <View key={weekday} style={[styles.day, { borderColor: palette.border }]}>
            <Text accessibilityRole="header" style={[styles.dayName, { color: palette.foreground }]}>
              {WEEKDAY_LABELS[weekday]}
            </Text>
            {shiftsThatDay.map((assignment) => {
              const shift = shiftsById.get(assignment.shift_id);
              return (
                <Text
                  key={`${weekday}-${assignment.shift_id}`}
                  style={[styles.shift, { color: palette.foreground }]}
                >
                  {shift ? toShiftLabel(shift) : "Shift"} · {STATION_LABELS[assignment.station]}
                </Text>
              );
            })}
          </View>
        );
      })}
    </View>
  );
}

const styles = StyleSheet.create({
  list: { gap: SPACING.double },
  day: { gap: SPACING.half, padding: SPACING.double, borderWidth: BORDER_WIDTH },
  dayName: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.body,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  shift: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body },
});
