import type { MySchedulePublic } from "@brigade/api-client";
import { useQuery } from "@tanstack/react-query";
import { type ReactElement, useEffect, useState } from "react";
import {
  ActivityIndicator,
  AppState,
  RefreshControl,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from "react-native";

import { AppButton } from "@/components/app-button";
import { AssignmentList } from "@/components/assignment-list";
import { ErrorState } from "@/components/error-state";
import { scheduleQueries } from "@/lib/api/my-schedule";
import { type ErrorCode, toAppError } from "@/lib/errors";
import { FONT_FAMILY, FONT_SIZES, SPACING, usePalette } from "@/lib/theme";
import { currentWeekStart } from "@/lib/week";

/** The signed-in worker's own shifts of the current week. Composes only: the data comes from the query. */
export function MyWeekScreen({ onSwitchUser }: { onSwitchUser: () => void }): ReactElement {
  const palette = usePalette();
  const weekStart = useCurrentWeekStart();
  const { data, error, isPending, isRefetching, refetch } = useQuery(scheduleQueries.week(weekStart));

  return (
    <ScrollView
      contentContainerStyle={styles.content}
      style={{ backgroundColor: palette.background }}
      refreshControl={<RefreshControl refreshing={isRefetching} onRefresh={() => void refetch()} />}
    >
      <Text accessibilityRole="header" style={[styles.title, { color: palette.foreground }]}>
        My week
      </Text>
      <Body
        isPending={isPending}
        errorCode={error ? toAppError(error).code : undefined}
        schedule={data}
        onRetry={() => void refetch()}
      />
      <View>
        <AppButton label="Switch user" onPress={onSwitchUser} />
      </View>
    </ScrollView>
  );
}

/** This week's Monday, recomputed when the app comes back to the foreground (it may have been open since last week). */
function useCurrentWeekStart(): string {
  const [weekStart, setWeekStart] = useState(() => currentWeekStart(new Date()));
  useEffect(() => {
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") setWeekStart(currentWeekStart(new Date()));
    });
    return () => subscription.remove();
  }, []);
  return weekStart;
}

type BodyProps = {
  isPending: boolean;
  errorCode: ErrorCode | undefined;
  schedule: MySchedulePublic | null | undefined; // null: the manager has not generated this week yet
  onRetry: () => void;
};

// The order of the 5 states: error without data → loading → empty → data (RX-RC-06).
function Body({ isPending, errorCode, schedule, onRetry }: BodyProps): ReactElement {
  const palette = usePalette();
  if (errorCode && !schedule) return <ErrorState code={errorCode} onRetry={onRetry} />;
  if (isPending) {
    return (
      <View accessibilityLabel="Loading your week" accessibilityRole="progressbar" style={styles.loading}>
        <ActivityIndicator color={palette.foreground} />
      </View>
    );
  }
  if (!schedule) return <Message text="No schedule for this week yet." />;
  if (schedule.assignments.length === 0) return <Message text="No shifts for you this week." />;
  return <AssignmentList schedule={schedule} />;
}

function Message({ text }: { text: string }): ReactElement {
  const palette = usePalette();
  return (
    <Text accessibilityRole="text" style={[styles.message, { color: palette.mutedForeground }]}>
      {text}
    </Text>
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
  message: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body },
});
