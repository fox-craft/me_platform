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
import { LauncherProvider } from "@/lib/launcher/context";
import type { LauncherApp } from "@/lib/launcher/apps";
import { SessionErrorRedirect } from "@/components/auth/SessionErrorRedirect";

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

export function Providers({ children, apps }: { children: React.ReactNode; apps: LauncherApp[] }) {
  return (
    <SessionProvider
      // Polls GET /api/auth/session every 4 minutes (and on window focus),
      // which re-invokes the `jwt` callback in auth.ts and transparently
      // refreshes the Keycloak access token (and the platform profile) before
      // it expires.
      refetchInterval={4 * 60}
      refetchOnWindowFocus
    >
      <SessionErrorRedirect />
      <AppRouterCacheProvider options={{ key: "mui" }}>
        <ColorModeProvider>
          <MuiThemeBridge>
            <NotifyProvider>
              <QueryProvider>
                <LauncherProvider apps={apps}>
                  <SidebarProvider>{children}</SidebarProvider>
                </LauncherProvider>
              </QueryProvider>
            </NotifyProvider>
          </MuiThemeBridge>
        </ColorModeProvider>
      </AppRouterCacheProvider>
    </SessionProvider>
  );
}
