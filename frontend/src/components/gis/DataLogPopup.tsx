"use client";

import { Box, Stack, Typography } from "@mui/material";
import type { DataLogPointProps } from "./map-config";

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <Stack direction="row" spacing={1.5} sx={{ justifyContent: "space-between" }}>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="caption" sx={{ fontWeight: 600, textAlign: "right", wordBreak: "break-all" }}>
        {value ?? "—"}
      </Typography>
    </Stack>
  );
}

/** Popup body for a clicked data log point (same for tiles and clusters). */
export function DataLogPopup({ props, color }: { props: DataLogPointProps; color: string }) {
  return (
    <Box sx={{ minWidth: 220 }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "center", mb: 1 }}>
        <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: color, flexShrink: 0 }} />
        <Typography variant="subtitle2" noWrap>
          {props.projectCode ?? "Unassigned project"}
        </Typography>
      </Stack>
      <Stack spacing={0.5}>
        <Row label="Program" value={props.programCode} />
        <Row label="Kobo asset" value={props.assetUid} />
        <Row label="Submissions in dump" value={props.submissionCount?.toLocaleString()} />
        <Row label="Dumped" value={props.createdDate ? new Date(props.createdDate.replace(" ", "T")).toLocaleString() : null} />
        <Row label="Data log" value={props.dataLogId.slice(0, 8) + "…"} />
      </Stack>
    </Box>
  );
}
