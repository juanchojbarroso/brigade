import { type ReactElement } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";

import { AppButton } from "@/components/app-button";
import { AvailabilitySelector } from "@/components/availability-selector";
import { ErrorState } from "@/components/error-state";
import { useAvailabilityDraft } from "@/hooks/use-availability-draft";
import { toAppError } from "@/lib/errors";
import { SAVED_MESSAGE, WEEKDAYS, WEEKDAY_LABELS, toShiftLabel, toShiftName } from "@/lib/labels";
import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, SPACING, usePalette } from "@/lib/theme";

/** Where I say, for each weekday and shift, whether I prefer, can or cannot work. Repeats every week until changed. */
export function AvailabilityScreen({ onSwitchUser }: { onSwitchUser: () => void }): ReactElement {
  const palette = usePalette();
  const { query, save, statusOf, change, saveAll } = useAvailabilityDraft();
  const { data, error, isPending, refetch } = query;

  return (
    <ScrollView contentContainerStyle={styles.content} style={{ backgroundColor: palette.background }}>
      <Text accessibilityRole="header" style={[styles.title, { color: palette.foreground }]}>
        Availability
      </Text>
      {error && !data && <ErrorState code={toAppError(error).code} onRetry={() => void refetch()} />}
      {isPending && !error && (
        <View
          accessibilityLabel="Loading your availability"
          accessibilityRole="progressbar"
          style={styles.loading}
        >
          <ActivityIndicator color={palette.foreground} />
        </View>
      )}
      {data && (
        <>
          {WEEKDAYS.map((weekday) => (
            <View key={weekday} style={[styles.day, { borderColor: palette.border }]}>
              <Text accessibilityRole="header" style={[styles.dayName, { color: palette.foreground }]}>
                {WEEKDAY_LABELS[weekday]}
              </Text>
              {data.shifts.map((shift) => {
                const slot = data.slots.find((s) => s.weekday === weekday && s.shift_id === shift.id);
                if (!slot) return null;
                return (
                  <View key={shift.id} style={styles.shift}>
                    <Text style={[styles.shiftName, { color: palette.mutedForeground }]}>
                      {toShiftLabel(shift)}
                    </Text>
                    <AvailabilitySelector
                      slotLabel={`${WEEKDAY_LABELS[weekday]} ${toShiftName(shift)}`}
                      value={statusOf(slot)}
                      onChange={(status) => change(slot, status)}
                    />
                  </View>
                );
              })}
            </View>
          ))}
          {save.error && <ErrorState code={toAppError(save.error).code} onRetry={() => saveAll(data)} />}
          {save.isSuccess && (
            <Text
              accessibilityRole="text"
              accessibilityLiveRegion="polite"
              style={[styles.saved, { color: palette.foreground }]}
            >
              {SAVED_MESSAGE}
            </Text>
          )}
          <View>
            <AppButton label="Save availability" isDisabled={save.isPending} onPress={() => saveAll(data)} />
          </View>
        </>
      )}
      <View>
        <AppButton label="Switch user" onPress={onSwitchUser} />
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: { gap: SPACING.double, padding: SPACING.double },
  title: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.heading,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  loading: { padding: SPACING.triple },
  day: { gap: SPACING.unit, padding: SPACING.double, borderWidth: BORDER_WIDTH },
  dayName: {
    fontFamily: FONT_FAMILY,
    fontSize: FONT_SIZES.body,
    fontWeight: "700",
    textTransform: "uppercase",
  },
  shift: { gap: SPACING.half },
  shiftName: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.small },
  saved: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body, fontWeight: "600" },
});
