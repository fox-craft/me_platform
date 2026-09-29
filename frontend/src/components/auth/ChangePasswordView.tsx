"use client";

import * as React from "react";
import Image from "next/image";
import { useRouter } from "next/navigation";
import { signOut, useSession } from "next-auth/react";
import { Alert, Box, Button, Card, Stack, TextField, Typography } from "@mui/material";
import { iamApi } from "@/lib/iam/api";
import { errorMessage } from "@/lib/notify";

const MIN_LENGTH = 8;

/**
 * Choose a new password. Invited users land here (src/proxy.ts) until they replace the
 * temporary password from their invitation email; others reach it from the user menu.
 */
export function ChangePasswordView({ callbackUrl }: { callbackUrl: string }) {
  const router = useRouter();
  const { data: session, update } = useSession();
  const forced = !!session?.user?.setPassword;
  const [current, setCurrent] = React.useState("");
  const [next, setNext] = React.useState("");
  const [confirm, setConfirm] = React.useState("");
  const [error, setError] = React.useState<string | null>(null);
  const [saving, setSaving] = React.useState(false);

  const mismatch = confirm.length > 0 && next !== confirm;
  const tooShort = next.length > 0 && next.length < MIN_LENGTH;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await iamApi.changePassword(current, next);
    } catch (err) {
      setError(errorMessage(err));
      setSaving(false);
      return;
    }
    try {
      // with data, update() is a POST that re-runs the jwt callback (trigger "update"), which clears
      // setPassword in the session cookie; a bare update() would only read the session
      await update({ passwordChanged: true });
    } finally {
      setSaving(false);
    }
    // full navigation, so proxy.ts sees the refreshed session cookie rather than a cached route
    window.location.assign(callbackUrl);
  }

  return (
    <Box sx={{ minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center", p: 3, bgcolor: "background.default" }}>
      <Card sx={{ width: "100%", maxWidth: 440, p: { xs: 3, sm: 4 } }}>
        <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", mb: 3 }}>
          <Image src="/mark.svg" alt="" width={32} height={32} />
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            IITA M&amp;E Platform
          </Typography>
        </Stack>
        <Typography variant="h5" sx={{ fontWeight: 700, mb: 0.5 }}>
          {forced ? "Set your password" : "Change password"}
        </Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
          {forced
            ? "Welcome! Replace the temporary password from your invitation email to continue."
            : "Enter your current password and choose a new one."}
        </Typography>
        <Stack component="form" spacing={2} onSubmit={submit}>
          {error && <Alert severity="error">{error}</Alert>}
          <TextField
            label={forced ? "Temporary password" : "Current password"}
            type="password"
            value={current}
            onChange={(e) => setCurrent(e.target.value)}
            autoComplete="current-password"
            required
            fullWidth
          />
          <TextField
            label="New password"
            type="password"
            value={next}
            onChange={(e) => setNext(e.target.value)}
            autoComplete="new-password"
            error={tooShort}
            helperText={`At least ${MIN_LENGTH} characters.`}
            required
            fullWidth
          />
          <TextField
            label="Confirm new password"
            type="password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            autoComplete="new-password"
            error={mismatch}
            helperText={mismatch ? "The passwords don't match." : " "}
            required
            fullWidth
          />
          <Button
            type="submit"
            variant="contained"
            size="large"
            disabled={saving || !current || next.length < MIN_LENGTH || next !== confirm}
            fullWidth
          >
            {saving ? "Saving…" : "Save password"}
          </Button>
          {forced ? (
            <Button variant="text" onClick={() => signOut({ callbackUrl: "/login" })}>
              Sign out
            </Button>
          ) : (
            <Button variant="text" onClick={() => router.back()}>
              Cancel
            </Button>
          )}
        </Stack>
      </Card>
    </Box>
  );
}
