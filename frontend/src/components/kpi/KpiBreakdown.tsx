"use client";

import * as React from "react";
import { Box, Card, Stack, ToggleButton, ToggleButtonGroup, Typography } from "@mui/material";
import { formatNumber } from "./kpi-format";
import { useKpiBreakdowns } from "@/lib/dashboard/queries";
import type { KpiTrend, OutcomeFilter } from "@/types/dashboard";

/** "age_group" → "age group". */
const words = (key: string) => key.replace(/[_-]+/g, " ").trim();
const capitalised = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);

/** Methods whose breakdown values add up to the total, so each can be shown as a share of it. */
const ADDITIVE = ["SUM", "COUNT", "DISTINCT_COUNT"];

/**
 * The KPI's value for the year along one of its disaggregates (sex, age group, …), with a
 * switch between them when it has several. Renders nothing for a KPI without breakdowns the
 * viewer may see. Mount it keyed by KPI so the chosen disaggregate resets with the KPI.
 */
export function KpiBreakdown({
  kpi,
  filter,
  year,
}: {
  kpi: KpiTrend;
  filter: OutcomeFilter;
  year: number;
}) {
  const breakdowns = useKpiBreakdowns(kpi.kpiId, filter);
  const [key, setKey] = React.useState<string | null>(null);
  // only disaggregates with a value in the year shown
  const available = (breakdowns.data ?? []).filter((b) => b.segments.some((s) => s.years[year] != null));
  const current = available.find((b) => b.key === key) ?? available[0];
  if (!current) return null;

  const rows = current.segments
    .map((s) => ({ label: capitalised(words(s.value)), value: s.years[year] ?? null }))
    .filter((r): r is { label: string; value: number } => r.value != null);
  const additive = ADDITIVE.includes(kpi.aggregationMethod);
  const total = rows.reduce((sum, r) => sum + r.value, 0);
  const max = Math.max(...rows.map((r) => r.value));
  // additive KPIs: share of the total; averages and ratios: length relative to the largest
  const width = (v: number) => {
    const base = additive ? total : max;
    return base > 0 ? Math.round((v / base) * 1000) / 10 : 0;
  };

  return (
    <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
      <Stack
        direction={{ xs: "column", sm: "row" }}
        spacing={1}
        sx={{ mb: 2, justifyContent: "space-between", alignItems: { sm: "center" } }}
      >
        <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
          {year} {kpi.kpiName.toLowerCase()}, by {words(current.key)}
        </Typography>
        {available.length > 1 && (
          <ToggleButtonGroup size="small" exclusive value={current.key} onChange={(_, k) => k && setKey(k)}>
            {available.map((b) => (
              <ToggleButton key={b.key} value={b.key} sx={{ py: 0.25, textTransform: "none" }}>
                {capitalised(words(b.key))}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
        )}
      </Stack>
      <Stack spacing={1.5}>
        {rows.map((row) => (
          <Stack key={row.label} direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
            <Typography variant="body2" sx={{ width: 96 }} noWrap title={row.label}>
              {row.label}
            </Typography>
            <Box sx={{ flex: 1, height: 14, borderRadius: 1, bgcolor: "action.hover", overflow: "hidden" }}>
              <Box sx={{ width: `${width(row.value)}%`, height: "100%", bgcolor: "statusOnTrack.main" }} />
            </Box>
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ width: 120, textAlign: "right", fontWeight: 700 }}
            >
              {formatNumber(row.value, kpi.unit)}
              {additive ? ` · ${width(row.value)}%` : ""}
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Card>
  );
}
