"use client";

import * as React from "react";
import { signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import { Alert, Button, Divider, Stack, Typography } from "@mui/material";
import MicrosoftIcon from "./icons/MicrosoftIcon";
import GoogleIcon from "./icons/GoogleIcon";

export function SSOButtons({
  callbackUrl,
  hasEntra,
  hasGoogle,
  mockAuthEnabled,
}: {
  callbackUrl: string;
  hasEntra: boolean;
  hasGoogle: boolean;
  mockAuthEnabled: boolean;
}) {
  const router = useRouter();
  const [loading, setLoading] = React.useState<string | null>(null);

  async function handleDemoSignIn(provider: "microsoft-entra-id" | "google") {
    setLoading(provider);
    const result = await signIn("demo-sso", {
      provider,
      demoUserId: `demo-${provider}`,
      redirect: false,
    });
    setLoading(null);
    if (!result?.error) router.push(callbackUrl);
  }

  const noRealProviders = !hasEntra && !hasGoogle;

  return (
    <Stack spacing={1.5}>
      {hasEntra && (
        <Button
          variant="outlined"
          size="large"
          startIcon={<MicrosoftIcon />}
          onClick={() => signIn("microsoft-entra-id", { callbackUrl })}
          fullWidth
        >
          Continue with Microsoft
        </Button>
      )}
      {hasGoogle && (
        <Button
          variant="outlined"
          size="large"
          startIcon={<GoogleIcon />}
          onClick={() => signIn("google", { callbackUrl })}
          fullWidth
        >
          Continue with Google
        </Button>
      )}

      {noRealProviders && !mockAuthEnabled && (
        <Alert severity="warning" variant="outlined">
          No SSO providers are configured. Set AZURE_AD_CLIENT_ID / GOOGLE_CLIENT_ID in .env.local to enable them.
        </Alert>
      )}

      {mockAuthEnabled && (
        <>
          {noRealProviders &&
            <Divider>
              <Typography variant="caption" color="text.secondary">Demo mode</Typography>
            </Divider>}
          <Button
            variant="text"
            size="small"
            disabled={loading === "microsoft-entra-id"}
            onClick={() => handleDemoSignIn("microsoft-entra-id")}
          >
            {hasEntra ? "Or sign in as a demo Microsoft user" : "Continue as demo Microsoft user"}
          </Button>
          <Button
            variant="text"
            size="small"
            disabled={loading === "google"}
            onClick={() => handleDemoSignIn("google")}
          >
            {hasGoogle ? "Or sign in as a demo Google user" : "Continue as demo Google user"}
          </Button>
        </>
      )}
    </Stack>
  );
}
