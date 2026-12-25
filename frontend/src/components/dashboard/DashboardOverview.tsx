"use client";

import * as React from "react";
import NextLink from "next/link";
import { Alert, Box, Button, Card, Stack, Typography } from "@mui/material";
import ArrowForwardRoundedIcon from "@mui/icons-material/ArrowForwardRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { DevelopedBy } from "@/components/layout/DevelopedBy";
import { KpiPerformanceByYear } from "./KpiPerformanceByYear";
import { StatStrip, type Stat } from "@/components/kpi/StatCard";
import {
  byKpiId,
  formatNumber,
  headline,
  series,
} from "@/components/kpi/kpi-format";
import { countriesOf } from "@/components/kpi/portfolio";
import { useKpiTrends, useProgramSummaries } from "@/lib/dashboard/queries";
import { useKpiOptions } from "@/lib/framework/queries";
import type { KpiTrend } from "@/types/dashboard";
import type { Kpi } from "@/types/framework";

/**
 * The outputs the overview leads with, by KPI code and in this order, under the name the
 * institution uses for them. One that isn't in the KPI registry (or that the viewer can't see)
 * is left out; nothing here is typed in by hand.
 */
const HEADLINE_OUTPUTS: { code: string; label: string }[] = [
  { code: "KPI 8", label: "Varieties released" },
  { code: "KPI 11", label: "Innovations developed" },
  { code: "KPI 6", label: "Delivery partners trained" },
  { code: "KPI 7", label: "National scientists trained" },
  { code: "KPI 4", label: "PhD & MSc students enrolled" },
  { code: "KPI 1", label: "Papers in Thomson-indexed journals" },
];

const NO_FILTER = {};
const sameCode = (a: string, b: string) =>
  a.replace(/\s+/g, "").toLowerCase() === b.replace(/\s+/g, "").toLowerCase();

/** "2025 · up 12% on 2024": the latest year and how it moved from the year with data before it. */
function yearAndChange(trend: KpiTrend | undefined): string {
  const points = series(trend);
  const latest = points[points.length - 1];
  if (!latest) return "no data yet";
  const previous = points[points.length - 2];
  if (!previous || previous.value === 0) return String(latest.year);
  const change =
    ((latest.value - previous.value) / Math.abs(previous.value)) * 100;
  if (Math.abs(change) < 0.5)
    return `${latest.year} · level with ${previous.year}`;
  return `${latest.year} · ${change > 0 ? "up" : "down"} ${Math.abs(change).toFixed(0)}% on ${previous.year}`;
}

function SectionCard({
  title,
  caption,
  href,
  linkLabel,
  children,
}: {
  title: string;
  caption: string;
  href: string;
  linkLabel: string;
  children: React.ReactNode;
}) {
  return (
    <Card sx={{ p: 2.5, height: "100%" }}>
      <Stack
        direction="row"
        sx={{
          mb: 1.5,
          justifyContent: "space-between",
          alignItems: "flex-start",
        }}
      >
        <Stack>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {title}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {caption}
          </Typography>
        </Stack>
        <Button
          size="small"
          component={NextLink}
          href={href}
          endIcon={<ArrowForwardRoundedIcon />}
        >
          {linkLabel}
        </Button>
      </Stack>
      {children}
    </Card>
  );
}

/**
 * The top of the dashboards: the institution's headline outputs, then its programs and KPIs at a
 * glance. It only signposts; the detail (trends, targets, breakdowns, filters) lives in the KPI,
 * programs and projects dashboards it links to.
 */
export function DashboardOverview() {
  // the same requests as the institutional KPIs page, so moving between the two reuses the cache
  const kpis = useKpiOptions<Kpi[]>({ select: (all) => all });
  const kpiIds = React.useMemo(
    () => (kpis.data ?? []).map((k) => k.id),
    [kpis.data],
  );
  const trends = useKpiTrends(kpiIds, NO_FILTER, "YEARS", { select: byKpiId });
  const programs = useProgramSummaries();

  const loadingKpis = kpis.isLoading || (kpiIds.length > 0 && trends.isLoading);
  const error = kpis.error ?? trends.error;

  const outputs: Stat[] = React.useMemo(
    () =>
      HEADLINE_OUTPUTS.flatMap(({ code, label }) => {
        const kpi = (kpis.data ?? []).find((k) => sameCode(k.code, code));
        if (!kpi) return [];
        const trend = trends.data?.get(kpi.id);
        const point = headline(trend);
        return [
          {
            label,
            value:
              point?.value != null ? formatNumber(point.value, kpi.unit) : "—",
            caption: yearAndChange(trend),
          },
        ];
      }),
    [kpis.data, trends.data],
  );

  const programRows = programs.data ?? [];
  const projects = new Set(programRows.flatMap((p) => p.projectIds)).size;
  const countries = countriesOf(programRows).length;

  return (
    <Stack spacing={3}>
      <PageHeader
        title="Overview"
        description={
          programs.data
            ? `At a glance: ${programRows.length} programs, ${projects} projects${
                countries
                  ? `, working in ${countries} ${countries === 1 ? "country" : "countries"}`
                  : ""
              }.`
            : "At a glance."
        }
      />

      {error && (
        <Alert severity="error">Could not load the KPIs: {error.message}</Alert>
      )}

      <Stack spacing={1}>
        {loadingKpis || outputs.length > 0 ? (
          <StatStrip
            stats={
              loadingKpis
                ? HEADLINE_OUTPUTS.map(({ label }) => ({ label, value: "" }))
                : outputs
            }
            loading={loadingKpis}
          />
        ) : (
          !error && (
            <Typography variant="body2" color="text.secondary">
              None of the headline KPIs are set up yet.
            </Typography>
          )
        )}
      </Stack>

      <SectionCard
        title="KPI performance over the years"
        caption="achievement by year against target; select a KPI to compare it across programs and projects"
        href="/dashboard/institutional-kpis"
        linkLabel={kpis.data ? `All ${kpis.data.length} KPIs` : "KPIs"}
      >
        <KpiPerformanceByYear kpis={kpis.data ?? []} trends={trends.data} loading={loadingKpis} />
      </SectionCard>
      <Box sx={{ display: "flex", justifyContent: "center", pt: 1 }}>
        <DevelopedBy height={44} />
      </Box>
    </Stack>
  );
}
