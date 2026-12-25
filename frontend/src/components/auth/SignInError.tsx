"use client";

import { Alert, Box, Button, Card, Stack, Typography } from "@mui/material";
import Image from "next/image";
import { signInErrorMessage, signInErrorSeverity } from "@/lib/auth-errors";

/** Why signing in to the platform didn't work, and the ways forward. */
export function SignInError({ code, switchAccountUrl }: { code?: string; switchAccountUrl: string | null }) {
  return (
    <Box sx={{ minHeight: "100vh", display: "grid", placeItems: "center", p: 2, bgcolor: "background.default" }}>
      <Card sx={{ width: "100%", maxWidth: 460, p: { xs: 3, sm: 4 } }}>
        <Stack spacing={2.5}>
          <Image src="/logo.png" alt="Integrated Data Collection and M&E System" width={160} height={50} priority />
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            You can&apos;t use the platform yet
          </Typography>
          <Alert severity={signInErrorSeverity(code)}>{signInErrorMessage(code) ?? "Sign-in failed. Please try again."}</Alert>
          <Stack spacing={1.5}>
            <Button variant="contained" size="large" href="/login" fullWidth>
              Try again
            </Button>
            {switchAccountUrl && (
              <Button variant="outlined" color="inherit" size="large" href={switchAccountUrl} fullWidth>
                Use a different account
              </Button>
            )}
          </Stack>
        </Stack>
      </Card>
    </Box>
  );
}
