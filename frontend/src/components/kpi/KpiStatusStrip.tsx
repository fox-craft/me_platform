"use client";

import { Box, Card, Grid, Skeleton, Stack, Typography } from "@mui/material";
import { headline } from "./kpi-format";
import type { KpiStatus, KpiTrend } from "@/types/dashboard";

export type KpiStatusCounts = Record<KpiStatus, number>;

const STATUS_STRIP: { status: KpiStatus; color: string; label: string }[] = [
  { status: "ON_TRACK", color: "statusOnTrack.main", label: "KPIs on track" },
  { status: "AT_RISK", color: "statusAtRisk.main", label: "at risk (80–99% of target)" },
  { status: "OFF_TRACK", color: "statusDelayed.main", label: "off track" },
  { status: "NO_TARGET", color: "text.disabled", label: "without data or target" },
];

/** How many of the trends stand at each status, each KPI judged on its latest year with data. */
export function countStatuses(trends: KpiTrend[]): KpiStatusCounts {
  const counts: KpiStatusCounts = { ON_TRACK: 0, AT_RISK: 0, OFF_TRACK: 0, NO_TARGET: 0 };
  trends.forEach((t) => (counts[headline(t)?.status ?? "NO_TARGET"] += 1));
  return counts;
}

/** The four status tiles heading the institution, program and project dashboards. */
export function KpiStatusStrip({ counts, loading = false }: { counts: KpiStatusCounts; loading?: boolean }) {
  return (
    <Grid container spacing={2}>
      {STATUS_STRIP.map((s) => (
        <Grid key={s.status} size={{ xs: 12, sm: 6, md: 3 }}>
          <Card sx={{ p: 2, height: "100%" }}>
            <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
              <Box
                component="span"
                sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: s.color, display: "inline-block" }}
              />
              <Typography variant="h6" sx={{ fontWeight: 700 }} className="tabular-nums">
                {loading ? <Skeleton width={24} /> : counts[s.status]}
              </Typography>
              <Typography variant="body2" color="text.secondary">
                {s.label}
              </Typography>
            </Stack>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
}
