"use client";

import * as React from "react";
import { Alert, Box, Button, Card, CircularProgress, Stack, Typography } from "@mui/material";
import Image from "next/image";
import { signIn } from "next-auth/react";
import { PasswordLoginForm } from "./PasswordLoginForm";
import { signInErrorMessage, signInErrorSeverity } from "@/lib/auth-errors";

/**
 * The sign-in screen. Normally it only shows "Redirecting…" while it hands over to Keycloak;
 * it stays when sign-in was refused (error), so the user sees why and can try again or switch
 * account. identityProvider (?idp=) skips Keycloak's chooser and goes straight to that
 * organisation's SSO (kc_idp_hint). Mock mode signs in with the demo accounts instead.
 */
export function LoginView({
  callbackUrl,
  error,
  identityProvider,
  mocksEnabled,
  switchAccountUrl,
}: {
  callbackUrl: string;
  error?: string;
  identityProvider?: string;
  /** USE_MOCKS: the in-memory demo backend (demo accounts) instead of Keycloak + the API */
  mocksEnabled: boolean;
  switchAccountUrl: string | null;
}) {
  const startSignIn = React.useCallback(
    () =>
      signIn("keycloak", { redirectTo: callbackUrl }, identityProvider ? { kc_idp_hint: identityProvider } : undefined),
    [callbackUrl, identityProvider]
  );

  const redirecting = !mocksEnabled && !error;
  React.useEffect(() => {
    if (redirecting) void startSignIn();
  }, [redirecting, startSignIn]);

  return (
    <Box sx={{ minHeight: "100vh", display: "flex" }}>
      {/* Brand panel (Keycloak's login theme mirrors this layout) */}
      <Stack
        sx={{
          display: { xs: "none", md: "flex" },
          width: "42%",
          bgcolor: "brand.navy",
          color: "common.white",
          p: 6,
          justifyContent: "space-between",
        }}
      >
        <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
          <Image src="/mark.svg" alt="" width={40} height={40} />
          <Typography variant="h6" sx={{ fontWeight: 700 }}>
            IITA M&amp;E Platform
          </Typography>
        </Stack>
        <Stack spacing={2} sx={{ maxWidth: 380 }}>
          <Typography variant="h4" sx={{ lineHeight: 1.25, fontWeight: 700 }}>
            Track every program, project, and KPI in one place.
          </Typography>
          <Typography variant="body1" sx={{ color: "rgba(255,255,255,0.7)" }}>
            A single source of truth for institutional, program, and project performance across IITA&apos;s
            research-for-development portfolio.
          </Typography>
        </Stack>
        <Typography variant="caption" sx={{ color: "rgba(255,255,255,0.45)" }}>
          © {new Date().getFullYear()} International Institute of Tropical Agriculture
        </Typography>
      </Stack>

      {/* Form panel */}
      <Box sx={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", p: { xs: 2, sm: 3 }, bgcolor: "background.default" }}>
        <Card sx={{ width: "100%", maxWidth: 440, p: { xs: 3, sm: 4 } }}>
          <Stack spacing={0.5} sx={{ mb: 3 }}>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Sign in
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {mocksEnabled
                ? "Demo mode: sign in with a demo account."
                : "Use your IITA account or your organisation's single sign-on."}
            </Typography>
          </Stack>

          {error && (
            <Alert severity={signInErrorSeverity(error)} sx={{ mb: 2 }}>
              {signInErrorMessage(error)}
            </Alert>
          )}

          {mocksEnabled ? (
            <>
              <PasswordLoginForm callbackUrl={callbackUrl} demo />
              <Box sx={{ mt: 3, p: 1.5, borderRadius: 1.5, bgcolor: "action.hover" }}>
                <Typography variant="caption" color="text.secondary" component="div" sx={{ fontWeight: 600, mb: 0.5 }}>
                  Demo accounts
                </Typography>
                <Typography variant="caption" color="text.secondary" component="div">
                  admin@iita.org · program.admin@iita.org · me.officer@iita.org — password Passw0rd!
                </Typography>
              </Box>
            </>
          ) : redirecting ? (
            <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", color: "text.secondary" }} role="status">
              <CircularProgress size={20} />
              <Typography variant="body2">Redirecting to IITA sign-in…</Typography>
            </Stack>
          ) : (
            <Stack spacing={1.5}>
              <Button variant="contained" size="large" fullWidth onClick={() => void startSignIn()}>
                Try again
              </Button>
              {switchAccountUrl && (
                <Button variant="outlined" color="secondary" size="large" fullWidth href={switchAccountUrl}>
                  Use a different account
                </Button>
              )}
            </Stack>
          )}
        </Card>
      </Box>
    </Box>
  );
}
