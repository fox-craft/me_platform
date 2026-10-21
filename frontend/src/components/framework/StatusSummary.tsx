"use client";

import { Box, Stack, Typography } from "@mui/material";
import type { KpiStatus } from "@/types/dashboard";

const ORDER: { status: KpiStatus; color: string; label: string }[] = [
  { status: "ON_TRACK", color: "statusOnTrack.main", label: "On track" },
  { status: "AT_RISK", color: "statusAtRisk.main", label: "At risk" },
  { status: "OFF_TRACK", color: "statusDelayed.main", label: "Off track" },
  { status: "NO_TARGET", color: "text.disabled", label: "No target" },
];

/** How many of the given statuses are on track, at risk, off track or without a target. */
export function StatusSummary({ statuses }: { statuses: KpiStatus[] }) {
  return (
    <Stack direction="row" sx={{ columnGap: 1.5, rowGap: 0.5, flexWrap: "wrap", alignItems: "center", pt: 0.5 }}>
      {ORDER.map(({ status, color, label }) => (
        <Stack key={status} direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
          <Box component="span" sx={{ width: 9, height: 9, borderRadius: "50%", bgcolor: color }} />
          <Typography variant="caption" className="tabular-nums" sx={{ fontWeight: 700 }}>
            {statuses.filter((s) => s === status).length}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {label}
          </Typography>
        </Stack>
      ))}
    </Stack>
  );
}
