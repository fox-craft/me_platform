"use client";

import * as React from "react";
import Link from "next/link";
import { Button, Chip, IconButton, Stack, TextField, Tooltip, Typography } from "@mui/material";
import EditNoteRoundedIcon from "@mui/icons-material/EditNoteRounded";
import OpenInNewRoundedIcon from "@mui/icons-material/OpenInNewRounded";
import ContentCopyRoundedIcon from "@mui/icons-material/ContentCopyRounded";
import { useNotify } from "@/lib/notify";
import type { ProjectForm } from "@/types/forms";

/**
 * The caller's ways into a form they collect with: fill it in here (Enketo inside the
 * platform), in Enketo's own page (works offline once opened), or in KoboCollect with the
 * server URL. The links carry the user's personal data collector token, which is what makes
 * their submissions count as theirs.
 */
export function CollectorLinks({ form, dense = false }: { form: ProjectForm; dense?: boolean }) {
  const notify = useNotify();
  const mine = form.myCollector;
  if (!mine) return null;
  if (mine.status !== "ACTIVE" || !mine.enketoUrl) {
    return (
      <Chip
        size="small"
        color={mine.status === "FAILED" ? "error" : "default"}
        label={mine.status === "FAILED" ? "Your link couldn't be prepared; ask your administrator" : "Preparing your link…"}
      />
    );
  }
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(mine.collectUrl ?? "");
      notify("KoboCollect server URL copied");
    } catch {
      notify("Couldn't copy; select the URL and copy it", "error");
    }
  };
  return (
    <Stack spacing={1.25}>
      <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
        <Button component={Link} href={`/admin/framework/forms/${form.id}`} variant="contained" startIcon={<EditNoteRoundedIcon />}>
          Fill in
        </Button>
        <Button href={mine.enketoUrl} target="_blank" rel="noopener" variant="outlined" color="inherit"
          endIcon={<OpenInNewRoundedIcon />}>
          Open web form
        </Button>
      </Stack>
      {!dense && mine.collectUrl && (
        <Stack spacing={0.5}>
          <Typography variant="caption" color="text.secondary">
            KoboCollect (Android): add a project with this server URL; no username or password needed.
          </Typography>
          <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
            <TextField size="small" value={mine.collectUrl} fullWidth slotProps={{ htmlInput: { readOnly: true } }} />
            <Tooltip title="Copy">
              <IconButton onClick={copy} aria-label="Copy KoboCollect server URL">
                <ContentCopyRoundedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Stack>
          <Typography variant="caption" color="text.secondary">
            The links are personal: don&apos;t share them. Submissions made with them are recorded as yours.
          </Typography>
        </Stack>
      )}
    </Stack>
  );
}
