"use client";

import * as React from "react";
import { signIn } from "next-auth/react";
import { useRouter } from "next/navigation";
import { Alert, Button, Stack, TextField, Typography } from "@mui/material";

type Step = "id" | "otp";

export function OtpLoginForm({ callbackUrl }: { callbackUrl: string }) {
  const router = useRouter();
  const [step, setStep] = React.useState<Step>("id");
  const [uniqueId, setUniqueId] = React.useState("254712345678");
  const [otp, setOtp] = React.useState("");
  const [challengeId, setChallengeId] = React.useState<string | null>(null);
  const [maskedContact, setMaskedContact] = React.useState<string | null>(null);
  const [devOtp, setDevOtp] = React.useState<string | null>(null);
  const [error, setError] = React.useState<string | null>(null);
  const [loading, setLoading] = React.useState(false);

  async function handleRequestOtp(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError(null);
    const res = await fetch("/api/auth/otp/request", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ uniqueId }),
    });
    setLoading(false);
    if (!res.ok) {
      setError("We couldn't find an account with that phone number or ID.");
      return;
    }
    const data = await res.json();
    setChallengeId(data.challengeId);
    setMaskedContact(data.maskedContact);
    setDevOtp(data.devOtp ?? null);
    setStep("otp");
  }

  async function handleVerifyOtp(e: React.FormEvent) {
    e.preventDefault();
    if (!challengeId) return;
    setLoading(true);
    setError(null);
    const result = await signIn("otp", { uniqueId, otp, challengeId, redirect: false });
    setLoading(false);
    if (result?.error) {
      setError("That code didn't match. Please try again.");
      return;
    }
    router.push(callbackUrl);
  }

  if (step === "id") {
    return (
      <Stack component="form" spacing={2} onSubmit={handleRequestOtp}>
        {error && <Alert severity="error">{error}</Alert>}
        <TextField
          label="Phone number or national ID"
          value={uniqueId}
          onChange={(e) => setUniqueId(e.target.value)}
          required
          fullWidth
        />
        <Button type="submit" variant="contained" size="large" disabled={loading} fullWidth>
          {loading ? "Sending code…" : "Send code"}
        </Button>
      </Stack>
    );
  }

  return (
    <Stack component="form" spacing={2} onSubmit={handleVerifyOtp}>
      {error && <Alert severity="error">{error}</Alert>}
      <Typography variant="body2" color="text.secondary">
        We sent a one-time code to {maskedContact}.
      </Typography>
      {devOtp && (
        <Alert severity="info" variant="outlined">
          Demo mode — the code is <strong>{devOtp}</strong>.
        </Alert>
      )}
      <TextField
        label="One-time code"
        value={otp}
        onChange={(e) => setOtp(e.target.value)}
        required
        fullWidth
        slotProps={{ htmlInput: { inputMode: "numeric", maxLength: 6 } }}
      />
      <Button type="submit" variant="contained" size="large" disabled={loading} fullWidth>
        {loading ? "Verifying…" : "Verify & sign in"}
      </Button>
      <Button variant="text" onClick={() => setStep("id")} disabled={loading}>
        Use a different ID
      </Button>
    </Stack>
  );
}
