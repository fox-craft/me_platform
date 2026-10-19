"use client";

import Link from "next/link";
import { Alert, Box, Button, Skeleton, Stack, Typography } from "@mui/material";
import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import { useMyForm } from "@/lib/forms/queries";
import { errorMessage } from "@/lib/notify";

/**
 * Fill in a form inside the platform: Enketo, framed, opened with the user's personal data
 * collector link, so the submission is recorded as theirs.
 */
export function CollectView({ formId }: { formId: string }) {
  const form = useMyForm(formId);
  const mine = form.data?.myCollector;
  const ready = mine?.status === "ACTIVE" && !!mine.enketoUrl;

  return (
    // fills the height left between the top bar and the footer (AppShell's content area is a flex column)
    <Stack spacing={1.5} sx={{ flex: 1, minHeight: 0 }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "center", justifyContent: "space-between", flexWrap: "wrap" }}>
        <Stack direction="row" spacing={1} sx={{ alignItems: "center", minWidth: 0 }}>
          <Button component={Link} href="/admin/framework/forms" size="small" color="inherit" startIcon={<ArrowBackRoundedIcon />}>
            Forms
          </Button>
          {form.data && (
            <Typography variant="subtitle1" noWrap sx={{ fontWeight: 600 }}>
              {form.data.name} · {form.data.project.code}
            </Typography>
          )}
        </Stack>
        {ready && (
          <Button href={mine!.enketoUrl!} target="_blank" rel="noopener" size="small" endIcon={<OpenInNewRoundedIcon />}>
            Open in its own tab
          </Button>
        )}
      </Stack>
      {form.isLoading && <Skeleton variant="rounded" sx={{ flex: 1, minHeight: 480 }} />}
      {form.error && <Alert severity="error">{errorMessage(form.error)}</Alert>}
      {form.data && !mine && (
        <Alert severity="info">You are not assigned to collect data with this form. Ask your project&apos;s data manager.</Alert>
      )}
      {form.data && mine && !ready && (
        <Alert severity={mine.status === "FAILED" ? "error" : "info"}>
          {mine.status === "FAILED"
            ? "Your personal link couldn't be prepared. Ask your administrator to retry."
            : "Your personal link is being prepared; this page updates when it's ready."}
        </Alert>
      )}
      {ready && (
        <Box
          component="iframe"
          title={form.data?.name ?? "Form"}
          src={mine!.enketoUrl!}
          // Enketo needs its own origin's storage (offline queue) and geolocation for geopoints
          allow="geolocation; camera; microphone"
          sx={{ flex: 1, minHeight: 560, width: "100%", border: "1px solid", borderColor: "divider", borderRadius: 2, bgcolor: "#fff" }}
        />
      )}
    </Stack>
  );
}
