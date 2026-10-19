"use client";

import * as React from "react";
import { Card, Grid, Skeleton, Stack, Typography } from "@mui/material";

export interface Stat {
  label: string;
  /** the headline figure, already formatted */
  value: React.ReactNode;
  /** a smaller prefix on the same line, e.g. a currency sign */
  unit?: string;
  /** what qualifies it, e.g. "62% on track" */
  caption?: React.ReactNode;
}

/** One headline figure of a dashboard. */
export function StatCard({ stat, loading = false }: { stat: Stat; loading?: boolean }) {
  return (
    <Card sx={{ p: 2.5, height: "100%" }}>
      <Stack spacing={1}>
        <Typography variant="body2" color="text.secondary">
          {stat.label}
        </Typography>
        <Typography variant="h4" className="tabular-nums" sx={{ fontWeight: 700, lineHeight: 1.15, whiteSpace: "nowrap" }}>
          {loading ? (
            <Skeleton width={90} />
          ) : (
            <>
              {stat.unit && (
                <Typography component="span" sx={{ fontSize: "0.6em", fontWeight: 600, mr: 0.5, color: "text.secondary" }}>
                  {stat.unit}
                </Typography>
              )}
              {stat.value}
            </>
          )}
        </Typography>
        <Typography variant="caption" color="text.secondary" sx={{ minHeight: 18 }}>
          {loading ? "" : stat.caption}
        </Typography>
      </Stack>
    </Card>
  );
}

/** The summary strip heading a dashboard: its headline figures side by side. */
export function StatStrip({ stats, loading = false }: { stats: Stat[]; loading?: boolean }) {
  return (
    <Grid container spacing={2}>
      {stats.map((stat) => (
        <Grid key={stat.label} size={{ xs: 12, sm: 6, md: 4, lg: 12 / Math.min(stats.length, 6) }}>
          <StatCard stat={stat} loading={loading} />
        </Grid>
      ))}
    </Grid>
  );
}
