import type { DemoUserPublic } from "@brigade/api-client";
import { useQuery } from "@tanstack/react-query";
import type { ReactElement } from "react";
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from "react-native";

import { ErrorState } from "@/components/error-state";
import { userQueries } from "@/lib/api/users";
import { toAppError } from "@/lib/errors";
import { saveToken } from "@/lib/session";
import { BORDER_WIDTH, FONT_FAMILY, FONT_SIZES, MIN_TOUCH_TARGET, SPACING, usePalette } from "@/lib/theme";

/** Pick who you are among the seeded workers. Stands in for a login in the demo. */
export function UserSwitcherScreen({ onPicked }: { onPicked: () => void }): ReactElement {
  const palette = usePalette();
  const { data, error, isPending, refetch } = useQuery(userQueries.demo());

  async function handlePick(user: DemoUserPublic): Promise<void> {
    await saveToken(user.demo_token);
    onPicked();
  }

  return (
    <ScrollView contentContainerStyle={styles.content} style={{ backgroundColor: palette.background }}>
      <Text accessibilityRole="header" style={[styles.title, { color: palette.foreground }]}>
        Who are you?
      </Text>
      {error ? (
        <ErrorState code={toAppError(error).code} onRetry={() => void refetch()} />
      ) : isPending ? (
        <View accessibilityLabel="Loading users" accessibilityRole="progressbar">
          <ActivityIndicator color={palette.foreground} />
        </View>
      ) : data === null ? (
        <Text style={[styles.message, { color: palette.mutedForeground }]}>
          This API has no demo users. Ask for demo mode to be turned on.
        </Text>
      ) : (
        <View style={styles.list}>
          {data
            .filter((user) => user.role === "worker")
            .map((user) => (
              <Pressable
                key={user.demo_token}
                accessibilityRole="button"
                accessibilityLabel={`${user.name}, ${user.restaurant_name}`}
                onPress={() => void handlePick(user)}
                style={[styles.user, { borderColor: palette.border }]}
              >
                <Text style={[styles.name, { color: palette.foreground }]}>{user.name}</Text>
                <Text style={[styles.restaurant, { color: palette.mutedForeground }]}>
                  {user.restaurant_name}
                </Text>
              </Pressable>
            ))}
        </View>
      )}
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
  list: { gap: SPACING.unit },
  user: { minHeight: MIN_TOUCH_TARGET, padding: SPACING.double, borderWidth: BORDER_WIDTH },
  name: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body, fontWeight: "700" },
  restaurant: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.small },
  message: { fontFamily: FONT_FAMILY, fontSize: FONT_SIZES.body },
});
