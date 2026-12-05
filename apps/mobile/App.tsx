import { QueryClientProvider } from "@tanstack/react-query";
import { StatusBar } from "expo-status-bar";
import { type ReactElement, useEffect, useState } from "react";
import { Platform, SafeAreaView, View } from "react-native";

import { TabBar, type Tab } from "@/components/tab-bar";
import { createQueryClient } from "@/lib/query-client";
import { clearToken, readToken } from "@/lib/session";
import { BORDER_WIDTH, WEB_MAX_WIDTH, usePalette } from "@/lib/theme";
import { AvailabilityScreen } from "@/screens/availability-screen";
import { MyWeekScreen } from "@/screens/my-week-screen";
import { ProfileScreen } from "@/screens/profile-screen";
import { UserSwitcherScreen } from "@/screens/user-switcher-screen";

const queryClient = createQueryClient();

type SignInState = "loading" | "signed_in" | "signed_out";

export default function App(): ReactElement {
  const palette = usePalette();
  const [signIn, setSignIn] = useState<SignInState>("loading");
  const [tab, setTab] = useState<Tab>("availability");
  const [weekOffset, setWeekOffset] = useState(0); // weeks from the current one, for "My assignments"

  useEffect(() => {
    void readToken().then((token) => setSignIn(token ? "signed_in" : "signed_out"));
  }, []);

  async function handleSwitchUser(): Promise<void> {
    await clearToken();
    queryClient.clear(); // the next worker must never see the previous one's cached schedule
    setSignIn("signed_out");
    setTab("availability");
    setWeekOffset(0);
  }

  return (
    <QueryClientProvider client={queryClient}>
      {/* On the web, a wide window shows the app at phone width, framed, instead of stretching it. */}
      <View style={{ flex: 1, backgroundColor: palette.muted }}>
        <SafeAreaView
          style={[
            { flex: 1, backgroundColor: palette.background },
            Platform.OS === "web" && {
              width: "100%",
              maxWidth: WEB_MAX_WIDTH,
              alignSelf: "center",
              borderLeftWidth: BORDER_WIDTH,
              borderRightWidth: BORDER_WIDTH,
              borderColor: palette.border,
            },
          ]}
        >
          {signIn === "signed_in" && (
            <>
              {/* All stay mounted so the availability draft survives a tab switch. */}
              <View style={{ flex: 1, display: tab === "availability" ? "flex" : "none" }}>
                <AvailabilityScreen />
              </View>
              <View style={{ flex: 1, display: tab === "my_week" ? "flex" : "none" }}>
                <MyWeekScreen weekOffset={weekOffset} onWeekOffsetChange={setWeekOffset} />
              </View>
              <View style={{ flex: 1, display: tab === "profile" ? "flex" : "none" }}>
                <ProfileScreen onSwitchUser={() => void handleSwitchUser()} />
              </View>
              <TabBar current={tab} onChange={setTab} />
            </>
          )}
          {signIn === "signed_out" && <UserSwitcherScreen onPicked={() => setSignIn("signed_in")} />}
          <StatusBar style="auto" />
        </SafeAreaView>
      </View>
    </QueryClientProvider>
  );
}
