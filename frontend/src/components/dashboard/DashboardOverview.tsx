"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Button,
  Card,
  CardActionArea,
  Chip,
  Grid,
  Skeleton,
  Stack,
  Typography,
} from "@mui/material";
import ArrowForwardRoundedIcon from "@mui/icons-material/ArrowForwardRounded";
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { KpiStatusDots } from "@/components/kpi/KpiStatusDots";
import { StatStrip, type Stat } from "@/components/kpi/StatCard";
import {
  byKpiId,
  formatNumber,
  headline,
  series,
  yearsLabel,
} from "@/components/kpi/kpi-format";
import { compactMoney, countriesOf } from "@/components/kpi/portfolio";
import { useKpiTrends, useProgramSummaries } from "@/lib/dashboard/queries";
import { useKpiOptions } from "@/lib/framework/queries";
import type { KpiStatus, KpiTrend, ProgramSummary } from "@/types/dashboard";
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

/** Programs listed before "View all". */
const PROGRAMS_SHOWN = 5;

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

/** A row of an at-a-glance list; a link when it leads somewhere. */
function GlanceRow({
  href,
  children,
}: {
  href?: string;
  children: React.ReactNode;
}) {
  const content = (
    <Stack
      direction="row"
      spacing={2}
      sx={{
        py: 1.25,
        px: 1,
        alignItems: "center",
        justifyContent: "space-between",
      }}
    >
      {children}
    </Stack>
  );
  return (
    <Box
      sx={{
        borderBottom: "1px solid",
        borderColor: "divider",
        "&:last-of-type": { borderBottom: "none" },
      }}
    >
      {href ? (
        <CardActionArea
          component={NextLink}
          href={href}
          sx={{ borderRadius: 1 }}
        >
          {content}
        </CardActionArea>
      ) : (
        content
      )}
    </Box>
  );
}

function programCaption(program: ProgramSummary): string {
  const countries = program.areas?.admin0?.length ?? 0;
  const [budget] = Object.entries(program.budgets).sort((a, b) => b[1] - a[1]);
  return [
    `${program.projects} ${program.projects === 1 ? "project" : "projects"}`,
    countries
      ? `${countries} ${countries === 1 ? "country" : "countries"}`
      : null,
    yearsLabel(program.startYear ?? program.endYear, program.endYear),
    budget ? compactMoney(budget[1], budget[0]) : null,
  ]
    .filter(Boolean)
    .join(" · ");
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

  // KPIs by category, each KPI judged on its latest year with data
  const categories = React.useMemo(() => {
    const groups = new Map<
      string,
      { counts: Record<KpiStatus, number>; kpis: Kpi[] }
    >();
    for (const kpi of kpis.data ?? []) {
      const category = kpi.category?.trim() || "Other";
      const group = groups.get(category) ?? {
        counts: { ON_TRACK: 0, AT_RISK: 0, OFF_TRACK: 0, NO_TARGET: 0 },
        kpis: [],
      };
      group.counts[headline(trends.data?.get(kpi.id))?.status ?? "NO_TARGET"] +=
        1;
      group.kpis.push(kpi);
      groups.set(category, group);
    }
    return [...groups.entries()].map(([category, group]) => ({
      category,
      ...group,
      total: group.kpis.length,
    }));
  }, [kpis.data, trends.data]);

  const programRows = programs.data ?? [];
  const projects = new Set(programRows.flatMap((p) => p.projectIds)).size;
  const countries = countriesOf(programRows).length;

  return (
    <Stack spacing={3}>
      <PageHeader
        title="Overview"
        description={
          programs.data
            ? `IITA at a glance: ${programRows.length} programs, ${projects} projects${
                countries
                  ? `, working in ${countries} ${countries === 1 ? "country" : "countries"}`
                  : ""
              }.`
            : "IITA at a glance."
        }
      />

      {error && (
        <Alert severity="error">Could not load the KPIs: {error.message}</Alert>
      )}

      <Stack spacing={1}>
        <Typography variant="overline" color="text.secondary">
          Headline outputs
        </Typography>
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

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }}>
          <SectionCard
            title="Programs at a glance"
            caption="where each stands on its own KPIs"
            href="/dashboard/programs"
            linkLabel={
              programRows.length > PROGRAMS_SHOWN
                ? `All ${programRows.length} programs`
                : "Programs"
            }
          >
            {programs.error && (
              <Alert severity="error">
                Could not load the programs: {programs.error.message}
              </Alert>
            )}
            {programs.isLoading &&
              Array.from({ length: 4 }, (_, i) => (
                <Skeleton key={i} height={52} />
              ))}
            {programRows.slice(0, PROGRAMS_SHOWN).map((program) => (
              <GlanceRow
                key={program.programId}
                href={`/dashboard/programs/${program.programId}`}
              >
                <Stack sx={{ minWidth: 0 }}>
                  <Typography
                    variant="body2"
                    sx={{ fontWeight: 600 }}
                    noWrap
                    title={program.name}
                  >
                    {program.name}{" "}
                    <Typography
                      component="span"
                      variant="caption"
                      color="text.secondary"
                    >
                      ({program.code})
                    </Typography>
                  </Typography>
                  <Typography variant="caption" color="text.secondary" noWrap>
                    {programCaption(program)}
                  </Typography>
                </Stack>
                <Stack
                  direction="row"
                  spacing={1}
                  sx={{ alignItems: "center", flexShrink: 0 }}
                >
                  <KpiStatusDots
                    onTrack={program.onTrack}
                    atRisk={program.atRisk}
                    offTrack={program.offTrack}
                  />
                  <ChevronRightRoundedIcon fontSize="small" color="action" />
                </Stack>
              </GlanceRow>
            ))}
            {programs.data?.length === 0 && (
              <Typography variant="body2" color="text.secondary">
                No programs to show.
              </Typography>
            )}
          </SectionCard>
        </Grid>

        <Grid size={{ xs: 12, md: 6 }}>
          <SectionCard
            title="KPIs at a glance"
            caption="by category; select a KPI to compare it across programs and projects"
            href="/dashboard/institutional-kpis"
            linkLabel={kpis.data ? `All ${kpis.data.length} KPIs` : "KPIs"}
          >
            {loadingKpis &&
              Array.from({ length: 4 }, (_, i) => (
                <Skeleton key={i} height={52} />
              ))}
            {!loadingKpis &&
              categories.map(
                ({ category, counts, total, kpis: inCategory }) => (
                  <GlanceRow key={category}>
                    <Stack sx={{ minWidth: 0 }}>
                      <Typography
                        variant="body2"
                        sx={{ fontWeight: 600 }}
                        noWrap
                      >
                        {category}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {total} {total === 1 ? "KPI" : "KPIs"}
                        {counts.NO_TARGET
                          ? ` · ${counts.NO_TARGET} without data or target`
                          : ""}
                      </Typography>
                      {/* each KPI opens in the compare tool */}
                      <Stack
                        direction="row"
                        sx={{ flexWrap: "wrap", gap: 0.5, pt: 0.75 }}
                      >
                        {inCategory.map((kpi) => (
                          <Chip
                            key={kpi.id}
                            size="small"
                            variant="outlined"
                            clickable
                            component={NextLink}
                            href={`/dashboard/institutional-kpis/compare?kpiId=${kpi.id}`}
                            label={kpi.code}
                            title={`${kpi.name}: compare across programs and projects`}
                          />
                        ))}
                      </Stack>
                    </Stack>
                    <Box sx={{ flexShrink: 0 }}>
                      <KpiStatusDots
                        onTrack={counts.ON_TRACK}
                        atRisk={counts.AT_RISK}
                        offTrack={counts.OFF_TRACK}
                      />
                    </Box>
                  </GlanceRow>
                ),
              )}
            {!loadingKpis && categories.length === 0 && !error && (
              <Typography variant="body2" color="text.secondary">
                No KPIs defined yet.
              </Typography>
            )}
          </SectionCard>
        </Grid>
      </Grid>
    </Stack>
  );
}
