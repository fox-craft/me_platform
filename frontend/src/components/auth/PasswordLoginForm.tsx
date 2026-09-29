"use client";

import * as React from "react";
import { signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import { Alert, Button, Stack, TextField } from "@mui/material";
import { signInErrorMessage, signInErrorSeverity } from "@/lib/auth-errors";

export function PasswordLoginForm({ callbackUrl, demo = false }: { callbackUrl: string; demo?: boolean }) {
  const router = useRouter();
  const [email, setEmail] = React.useState(demo ? "admin@iita.org" : "");
  const [password, setPassword] = React.useState(demo ? "Passw0rd!" : "");
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(false);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    const result = await signIn("password", { email, password, redirect: false });
    setLoading(false);
    if (result?.error) {
      setError(result.code ?? "credentials");
      return;
    }
    // proxy.ts sends invited users to set their password first
    router.push(callbackUrl);
    router.refresh();
  }

  return (
    <Stack component="form" spacing={2} onSubmit={handleSubmit}>
      {error && <Alert severity={signInErrorSeverity(error)}>{signInErrorMessage(error)}</Alert>}
      <TextField
        label="Work email"
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        autoComplete="email"
        required
        fullWidth
      />
      <TextField
        label="Password"
        type="password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
        autoComplete="current-password"
        helperText="Invited by email? Use the temporary password from your invitation."
        required
        fullWidth
      />
      <Button type="submit" variant="contained" size="large" disabled={loading} fullWidth>
        {loading ? "Signing in…" : "Sign in"}
      </Button>
    </Stack>
  );
}
