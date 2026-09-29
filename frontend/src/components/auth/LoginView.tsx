"use client";

import * as React from "react";
import { Alert, Box, Card, Stack, Tab, Tabs, Typography } from "@mui/material";
import Image from "next/image";
import { PasswordLoginForm } from "./PasswordLoginForm";
import { OtpLoginForm } from "./OtpLoginForm";
import { SSOButtons } from "./SSOButtons";
import { signInErrorMessage, signInErrorSeverity } from "@/lib/auth-errors";

export function LoginView({
  callbackUrl,
  hasEntra,
  hasGoogle,
  mockAuthEnabled,
  mocksEnabled,
  error,
}: {
  callbackUrl: string;
  hasEntra: boolean;
  hasGoogle: boolean;
  mockAuthEnabled: boolean;
  /** USE_MOCKS: the in-memory demo backend (demo accounts) instead of the Spring Boot API */
  mocksEnabled: boolean;
  /** ?error=<code> after a refused Google/Microsoft sign-in */
  error?: string;
}) {
  // after an SSO refusal, open on the SSO tab so the message sits next to the buttons
  const [tab, setTab] = React.useState(error ? 2 : 0);

  return (
    <Box sx={{ minHeight: "100vh", display: "flex" }}>
      {/* Brand panel */}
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
      <Box sx={{ flex: 1, display: "flex", alignItems: "center", justifyContent: "center", p: 3, bgcolor: "background.default" }}>
        <Card sx={{ width: "100%", maxWidth: 440, p: { xs: 3, sm: 4 } }}>
          <Stack spacing={0.5} sx={{ mb: 3 }}>
            <Typography variant="h5" sx={{ fontWeight: 700 }}>
              Sign in
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Use your IITA account, a program participant ID, or single sign-on.
            </Typography>
          </Stack>

          {error && (
            <Alert severity={signInErrorSeverity(error)} sx={{ mb: 2 }}>
              {signInErrorMessage(error)}
            </Alert>
          )}

          <Tabs value={tab} onChange={(_, v) => setTab(v)} variant="fullWidth" sx={{ mb: 3 }}>
            <Tab label="Password" />
            <Tab label="Unique ID" />
            <Tab label="SSO" />
          </Tabs>

          {tab === 0 && <PasswordLoginForm callbackUrl={callbackUrl} demo={mocksEnabled} />}
          {tab === 1 && <OtpLoginForm callbackUrl={callbackUrl} />}
          {tab === 2 && (
            <SSOButtons
              callbackUrl={callbackUrl}
              hasEntra={hasEntra}
              hasGoogle={hasGoogle}
              mockAuthEnabled={mockAuthEnabled && mocksEnabled}
            />
          )}

          {mocksEnabled && (
            <Box sx={{ mt: 3, p: 1.5, borderRadius: 1.5, bgcolor: "action.hover" }}>
              <Typography variant="caption" color="text.secondary" component="div" sx={{ fontWeight: 600, mb: 0.5 }}>
                Demo accounts
              </Typography>
              <Typography variant="caption" color="text.secondary" component="div">
                admin@iita.org · program.admin@iita.org · me.officer@iita.org — password Passw0rd!
              </Typography>
              <Typography variant="caption" color="text.secondary" component="div">
                Unique ID 254712345678 — OTP code shown after &quot;Send code&quot;
              </Typography>
            </Box>
          )}
        </Card>
      </Box>
    </Box>
  );
}
