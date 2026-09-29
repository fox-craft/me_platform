"use client";

import * as React from "react";
import { SessionProvider } from "next-auth/react";
import { AppRouterCacheProvider } from "@mui/material-nextjs/v16-appRouter";
import { ThemeProvider, CssBaseline } from "@mui/material";
import { createAppTheme } from "@/lib/theme/theme";
import { ColorModeProvider, useColorMode } from "@/lib/theme/theme-context";
import { SidebarProvider } from "@/lib/layout/sidebar-context";
import { NotifyProvider } from "@/lib/notify";
import { QueryProvider } from "@/lib/query/client";

function MuiThemeBridge({ children }: { children: React.ReactNode }) {
  const { mode } = useColorMode();
  const theme = React.useMemo(() => createAppTheme(mode), [mode]);
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline />
      {children}
    </ThemeProvider>
  );
}

export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <SessionProvider
      // Polls GET /api/auth/session every 4 minutes (and on window focus),
      // which re-invokes the `jwt` callback in auth.ts and transparently
      // refreshes the backend access token before it expires. This is the
      // "background JWT refresh" mechanism referenced elsewhere in the app.
      refetchInterval={4 * 60}
      refetchOnWindowFocus
    >
      <AppRouterCacheProvider options={{ key: "mui" }}>
        <ColorModeProvider>
          <MuiThemeBridge>
            <NotifyProvider>
              <QueryProvider>
                <SidebarProvider>{children}</SidebarProvider>
              </QueryProvider>
            </NotifyProvider>
          </MuiThemeBridge>
        </ColorModeProvider>
      </AppRouterCacheProvider>
    </SessionProvider>
  );
}
