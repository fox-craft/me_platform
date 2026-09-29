"use client";

import { Box, Stack, Tooltip, Typography } from "@mui/material";

/** On-track / at-risk / off-track KPI counts as coloured dots. */
export function KpiStatusDots({ onTrack, atRisk, offTrack }: { onTrack: number; atRisk: number; offTrack: number }) {
  return (
    <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
      {(
        [
          ["statusOnTrack.main", onTrack, "on track"],
          ["statusAtRisk.main", atRisk, "at risk"],
          ["statusDelayed.main", offTrack, "off track"],
        ] as const
      ).map(([color, count, label]) => (
        <Tooltip key={label} title={`${count} KPIs ${label}`}>
          <Stack direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
            <Box component="span" sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: color }} />
            <Typography variant="caption" className="tabular-nums">
              {count}
            </Typography>
          </Stack>
        </Tooltip>
      ))}
    </Stack>
  );
}
