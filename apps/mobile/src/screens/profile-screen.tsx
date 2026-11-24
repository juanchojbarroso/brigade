import { useQuery } from "@tanstack/react-query";
import { type ReactElement } from "react";
import { ActivityIndicator, ScrollView, StyleSheet, Text, View } from "react-native";

import { AppButton } from "@/components/app-button";
import { ErrorState } from "@/components/error-state";
import { profileQueries } from "@/lib/api/my-profile";
import { toAppError } from "@/lib/errors";
import { STATION_LABELS, toWeeklyLimitLabel } from "@/lib/labels";
import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, SPACING, usePalette } from "@/lib/theme";

/** Who I am in the restaurant: my name, restaurant, station and weekly limit. Read-only; the manager owns them. */
export function ProfileScreen({ onSwitchUser }: { onSwitchUser: () => void }): ReactElement {
  const palette = usePalette();
  const { data, error, isPending, refetch } = useQuery(profileQueries.mine());

  return (
    <ScrollView contentContainerStyle={styles.content} style={{ backgroundColor: palette.background }}>
      <Text accessibilityRole="header" style={[styles.title, { color: palette.foreground }]}>
        Profile
      </Text>
      {error && !data && <ErrorState code={toAppError(error).code} onRetry={() => void refetch()} />}
      {isPending && !error && (
        <View
          accessibilityLabel="Loading your profile"
          accessibilityRole="progressbar"
          style={styles.loading}
        >
          <ActivityIndicator color={palette.foreground} />
        </View>
      )}
      {data && (
        <View style={[styles.rows, { borderColor: palette.border }]}>
          <Row label="Name" value={data.name} />
          <Row label="Restaurant" value={data.restaurant_name} />
          <Row label="Station" value={STATION_LABELS[data.station]} />
          <Row label="Weekly limit" value={toWeeklyLimitLabel(data.weekly_limit)} />
        </View>
      )}
      <View>
        <AppButton label="Switch user" onPress={onSwitchUser} />
      </View>
    </ScrollView>
  );
}

function Row({ label, value }: { label: string; value: string }): ReactElement {
  const palette = usePalette();
  return (
    <View style={styles.row}>
      <Text style={[styles.label, { color: palette.mutedForeground }]}>{label}</Text>
      <Text style={[styles.value, { color: palette.foreground }]}>{value}</Text>
    </View>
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
  rows: { borderWidth: BORDER_WIDTH, padding: SPACING.double, gap: SPACING.double },
  row: { gap: SPACING.unit },
  label: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body, textTransform: "uppercase" },
  value: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body, fontWeight: "600" },
});
