import { QueryClientProvider } from "@tanstack/react-query";
import { StatusBar } from "expo-status-bar";
import { type ReactElement, useEffect, useState } from "react";
import { SafeAreaView } from "react-native";

import { createQueryClient } from "@/lib/query-client";
import { clearToken, readToken } from "@/lib/session";
import { usePalette } from "@/lib/theme";
import { MyWeekScreen } from "@/screens/my-week-screen";
import { UserSwitcherScreen } from "@/screens/user-switcher-screen";

const queryClient = createQueryClient();

type SignInState = "loading" | "signed_in" | "signed_out";

export default function App(): ReactElement {
  const palette = usePalette();
  const [signIn, setSignIn] = useState<SignInState>("loading");

  useEffect(() => {
    void readToken().then((token) => setSignIn(token ? "signed_in" : "signed_out"));
  }, []);

  async function handleSwitchUser(): Promise<void> {
    await clearToken();
    queryClient.clear(); // the next worker must never see the previous one's cached schedule
    setSignIn("signed_out");
  }

  return (
    <QueryClientProvider client={queryClient}>
      <SafeAreaView style={{ flex: 1, backgroundColor: palette.background }}>
        {signIn === "signed_in" && <MyWeekScreen onSwitchUser={() => void handleSwitchUser()} />}
        {signIn === "signed_out" && <UserSwitcherScreen onPicked={() => setSignIn("signed_in")} />}
        <StatusBar style="auto" />
      </SafeAreaView>
    </QueryClientProvider>
  );
}
