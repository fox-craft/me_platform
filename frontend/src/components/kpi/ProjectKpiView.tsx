"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Card,
  Grid,
  Link,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import { StatusChip } from "@/components/common/StatusChip";
import { KpiTrendChart } from "./KpiTrendChart";
import { YearSelect } from "./YearSelect";
import { byKpiId, formatNumber, headline, isPercentUnit, series, yearsLabel, yearsWithData } from "./kpi-format";
import { useKpiOptions, useProgram } from "@/lib/framework/queries";
import { useKpiTrends, useProjectDataLogs, useProjectSummaries } from "@/lib/dashboard/queries";
import { usePermissions } from "@/lib/permissions";
import { AGGREGATION_LABELS, type Kpi } from "@/types/framework";
import { KPI_STATUS_LABELS, type DataLogSummary, type KpiTrend } from "@/types/dashboard";

/** Columns of the values-by-year table: the last five years with data, oldest first. */
const MAX_YEAR_COLUMNS = 5;

/** select: what the source-data panel shows, from the project's Kobo dumps. */
function provenance(logs: DataLogSummary[]) {
  const latestPerForm = new Map<string, DataLogSummary>();
  for (const log of logs) {
    const current = latestPerForm.get(log.assetUid);
    if (!current || (log.createdDate ?? "") > (current.createdDate ?? "")) latestPerForm.set(log.assetUid, log);
  }
  const latest = [...latestPerForm.values()];
  const lastSync = logs.reduce<string | null>(
    (max, l) => (l.createdDate && (!max || l.createdDate > max) ? l.createdDate : max),
    null,
  );
  return {
    forms: latestPerForm.size,
    // older dumps of a form repeat its submissions, so only the latest dump of each counts
    submissions: latest.reduce((sum, l) => sum + (l.submissionCount ?? 0), 0),
    dumps: logs.length,
    lastSync: lastSync ? new Date(lastSync).toLocaleString() : "never",
  };
}

function StatCard({ trend, year }: { trend: KpiTrend; year: number | null }) {
  const point = headline(trend, year);
  return (
    <Card sx={{ p: 2, height: "100%" }}>
      <Stack spacing={1}>
        <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
          <Typography variant="caption" color="text.secondary">
            {trend.kpiCode}
            {point ? ` · ${point.year}` : ""}
          </Typography>
          <StatusChip status={KPI_STATUS_LABELS[point?.status ?? "NO_TARGET"]} />
        </Stack>
        <Typography variant="body2" color="text.secondary">
          {trend.kpiName}
        </Typography>
        <Typography variant="h5" sx={{ fontWeight: 700 }} className="tabular-nums">
          {point?.value != null ? formatNumber(point.value, trend.unit) : "—"}
        </Typography>
        <Typography variant="caption" color="text.secondary">
          {isPercentUnit(trend.unit) ? "" : `${trend.unit ?? ""} · `}
          {point?.target != null ? `target ${formatNumber(point.target, trend.unit)}` : "no target"}
        </Typography>
      </Stack>
    </Card>
  );
}

/** The selected KPI's value by sex for the year, when the project's data has that breakdown. */
function SexSplit({
  kpi,
  filter,
  year,
}: {
  kpi: KpiTrend;
  filter: { programId: string; projectId: string };
  year: number;
}) {
  const valueIn = (trends: KpiTrend[]) => trends[0]?.points.find((p) => p.year === year)?.value ?? null;
  const female = useKpiTrends([kpi.kpiId], { ...filter, disaggregate: ["sex:female"] }, "YEARS", { select: valueIn });
  const male = useKpiTrends([kpi.kpiId], { ...filter, disaggregate: ["sex:male"] }, "YEARS", { select: valueIn });
  const f = female.data ?? null;
  const m = male.data ?? null;
  if (f == null && m == null) return null;
  const total = (f ?? 0) + (m ?? 0);
  const pct = (v: number | null) => (total && v != null ? Math.round((v / total) * 1000) / 10 : 0);

  return (
    <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
      <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 700 }}>
        {year} {kpi.kpiName.toLowerCase()}, by sex
      </Typography>
      <Stack spacing={1.5}>
        {(
          [
            ["Female", f, "statusOnTrack.main"],
            ["Male", m, "statusOnTrack.light"],
          ] as const
        ).map(([label, value, color]) => (
          <Stack key={label} direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
            <Typography variant="body2" sx={{ width: 64 }}>
              {label}
            </Typography>
            <Box sx={{ flex: 1, height: 14, borderRadius: 1, bgcolor: "action.hover", overflow: "hidden" }}>
              <Box sx={{ width: `${pct(value)}%`, height: "100%", bgcolor: color }} />
            </Box>
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ width: 120, textAlign: "right", fontWeight: 700 }}
            >
              {value != null ? `${formatNumber(value, kpi.unit)} · ${pct(value)}%` : "—"}
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Card>
  );
}

/** Screen 3 — Project view: stat cards, values-by-year table, featured trend and breakdown, provenance. */
export function ProjectKpiView({ programId, projectId }: { programId: string; projectId: string }) {
  const { has } = usePermissions();
  const [year, setYear] = React.useState<number | null>(null);
  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  const program = useProgram(programId);
  const summary = useProjectSummaries({ programId, projectId }, { select: (list) => list[0] ?? null });
  const project = summary.data;
  const filter = React.useMemo(() => ({ programId, projectId }), [programId, projectId]);
  // the project's own outcomes, for the KPIs it reports under this program
  const trends = useKpiTrends(project?.kpiIds ?? [], filter, "YEARS");
  const trendMap = React.useMemo(() => byKpiId(trends.data ?? []), [trends.data]);
  const rows = trends.data ?? [];
  const selected = (selectedId && trendMap.get(selectedId)) || rows[0];
  const selectedPoint = headline(selected, year);
  const definition = useKpiOptions<Kpi | undefined>({
    select: (all) => all.find((k) => k.id === selected?.kpiId),
    enabled: !!selected,
  });
  const canSeeData = has("data:view");
  const sources = useProjectDataLogs(projectId, { select: provenance, enabled: canSeeData });

  const years = React.useMemo(() => yearsWithData(trends.data), [trends.data]);
  const columns = [...years].slice(0, MAX_YEAR_COLUMNS).reverse();
  const loadingRows = summary.isLoading || ((project?.kpiIds.length ?? 0) > 0 && trends.isLoading);
  const error = summary.error ?? trends.error;
  const notFound = summary.isSuccess && !project;

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <Stack spacing={0.25}>
          <Typography variant="caption" color="text.secondary">
            <Link component={NextLink} href="/dashboard/institutional-kpis" underline="hover" color="inherit">
              Institution
            </Link>{" "}
            /{" "}
            <Link component={NextLink} href={`/dashboard/program-kpis/${programId}`} underline="hover" color="inherit">
              {program.data ? `${program.data.name} (${program.data.code})` : "Program"}
            </Link>{" "}
            / {project?.code ?? "…"}
          </Typography>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            {project ? `${project.code} · ${project.name}` : notFound ? "Project not found" : <Skeleton width={360} />}
          </Typography>
          {project?.summary && (
            <Typography variant="body2" color="text.secondary">
              {project.summary}
            </Typography>
          )}
        </Stack>
        {project && (
          <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
            <Typography variant="body2" color="text.secondary">
              {yearsLabel(project.firstYear, project.lastYear) ?? "no data yet"} · {project.kpiIds.length} KPIs ·{" "}
              {project.outcomeCount.toLocaleString()} outcome records
            </Typography>
            <YearSelect years={years} value={year} onChange={setYear} />
          </Stack>
        )}
      </Stack>

      {error && <Alert severity="error">{error.message}</Alert>}
      {notFound && (
        <Alert severity="warning">
          This project doesn&apos;t report under this program, or you don&apos;t have access to it.
        </Alert>
      )}

      {/* Stat cards */}
      <Grid container spacing={2}>
        {loadingRows
          ? Array.from({ length: 4 }, (_, i) => (
              <Grid key={i} size={{ xs: 12, sm: 6, md: 3 }}>
                <Skeleton variant="rounded" height={132} />
              </Grid>
            ))
          : rows.map((trend) => (
              <Grid key={trend.kpiId} size={{ xs: 12, sm: 6, md: 3 }}>
                <StatCard trend={trend} year={year} />
              </Grid>
            ))}
      </Grid>

      {project && !loadingRows && rows.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          This project has no indicators under this program yet.
        </Typography>
      )}

      {rows.length > 0 && (
        <Grid container spacing={3}>
          <Grid size={{ xs: 12, md: 8 }}>
            <Stack spacing={3}>
              {/* Values by year */}
              <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                  <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                    KPI values by year
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    select a row to feature it below
                  </Typography>
                </Stack>
                <TableContainer>
                  <Table size="small">
                    <TableHead>
                      <TableRow>
                        <TableCell sx={{ border: 0 }}>Indicator</TableCell>
                        {columns.map((y) => (
                          <TableCell key={y} sx={{ border: 0 }} align="right">
                            {y}
                          </TableCell>
                        ))}
                        <TableCell sx={{ border: 0 }} align="right">
                          Target {selectedPoint?.year ?? ""}
                        </TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {rows.map((trend) => {
                        const point = headline(trend, year);
                        return (
                          <TableRow
                            key={trend.kpiId}
                            hover
                            selected={trend.kpiId === selected?.kpiId}
                            onClick={() => setSelectedId(trend.kpiId)}
                            sx={{ cursor: "pointer" }}
                          >
                            <TableCell sx={{ border: 0 }}>
                              <Typography variant="body2">
                                {trend.kpiCode} · {trend.kpiName}
                              </Typography>
                            </TableCell>
                            {columns.map((y) => {
                              const p = trend.points.find((pt) => pt.year === y && pt.outcomeCount > 0);
                              return (
                                <TableCell key={y} sx={{ border: 0 }} align="right" className="tabular-nums">
                                  {p?.value != null ? formatNumber(p.value, trend.unit) : "—"}
                                </TableCell>
                              );
                            })}
                            <TableCell sx={{ border: 0 }} align="right">
                              <Typography variant="body2" sx={{ fontWeight: 700 }} className="tabular-nums">
                                {point?.target != null ? formatNumber(point.target, trend.unit) : "—"}
                              </Typography>
                            </TableCell>
                          </TableRow>
                        );
                      })}
                    </TableBody>
                  </Table>
                </TableContainer>
              </Card>

              {selected && (
                <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                  <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                    <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                      {selected.kpiCode} — {selected.kpiName}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      yearly · dashed line = target
                    </Typography>
                  </Stack>
                  {series(selected).length >= 2 ? (
                    <KpiTrendChart
                      data={series(selected)}
                      target={selectedPoint?.target ?? undefined}
                      isPercent={isPercentUnit(selected.unit)}
                    />
                  ) : (
                    <Typography variant="body2" color="text.secondary" sx={{ py: 3 }}>
                      Not enough years of data to draw a trend yet.
                    </Typography>
                  )}
                </Card>
              )}

              {selected && selectedPoint && (
                <SexSplit
                  key={`${selected.kpiId}-${selectedPoint.year}`}
                  kpi={selected}
                  filter={filter}
                  year={selectedPoint.year}
                />
              )}
            </Stack>
          </Grid>

          <Grid size={{ xs: 12, md: 4 }}>
            <Stack spacing={2}>
              {canSeeData && (
                <Card sx={{ p: 2.5 }}>
                  <Typography variant="subtitle1" sx={{ mb: 1.5, fontWeight: 700 }}>
                    Behind these numbers
                  </Typography>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                    sx={{ textTransform: "uppercase", fontWeight: 700 }}
                  >
                    Source data
                  </Typography>
                  {sources.error ? (
                    <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
                      Source data isn&apos;t available to you.
                    </Typography>
                  ) : (
                    <Stack spacing={1} sx={{ mt: 1 }}>
                      {[
                        ["Survey submissions", sources.data?.submissions.toLocaleString()],
                        ["Kobo forms feeding this project", sources.data?.forms.toLocaleString()],
                        ["Data dumps", sources.data?.dumps.toLocaleString()],
                        ["Outcome records", project?.outcomeCount.toLocaleString()],
                        ["Last sync", sources.data?.lastSync],
                      ].map(([label, value]) => (
                        <Stack key={label} direction="row" sx={{ justifyContent: "space-between" }}>
                          <Typography variant="body2" color="text.secondary">
                            {label}
                          </Typography>
                          <Typography variant="body2" sx={{ fontWeight: 600 }} className="tabular-nums">
                            {value ?? <Skeleton width={40} />}
                          </Typography>
                        </Stack>
                      ))}
                    </Stack>
                  )}
                </Card>
              )}

              {definition.data && (
                <Card sx={{ p: 2.5 }}>
                  <Typography
                    variant="caption"
                    color="text.secondary"
                    sx={{ textTransform: "uppercase", fontWeight: 700 }}
                  >
                    KPI definition · {definition.data.code}
                  </Typography>
                  <Typography variant="body2" sx={{ mt: 1 }}>
                    {definition.data.details || definition.data.name}
                  </Typography>
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: "block" }}>
                    {AGGREGATION_LABELS[definition.data.aggregationMethod]}
                    {definition.data.unit ? ` · ${definition.data.unit}` : ""}
                  </Typography>
                  {definition.data.sensitive && (
                    <Stack
                      direction="row"
                      spacing={0.75}
                      sx={{ mt: 1.5, p: 1, borderRadius: 1, bgcolor: "statusAtRisk.light", alignItems: "center" }}
                    >
                      <InfoOutlinedIcon sx={{ fontSize: 16, color: "statusAtRisk.dark" }} />
                      <Typography variant="caption" sx={{ color: "statusAtRisk.dark", fontWeight: 600 }}>
                        Fed by personal beneficiary data — breakdowns are only shown to authorised users
                      </Typography>
                    </Stack>
                  )}
                </Card>
              )}

              <Box
                sx={{
                  p: 2,
                  borderRadius: 2,
                  bgcolor: "statusOnTrack.light",
                  border: "1px solid",
                  borderColor: "divider",
                }}
              >
                <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
                  Each year&apos;s figure is computed from that year&apos;s outcomes with the KPI&apos;s aggregation
                  method (sums add up the year&apos;s reports; &ldquo;latest&rdquo; KPIs show the year-end snapshot).
                </Typography>
              </Box>
            </Stack>
          </Grid>
        </Grid>
      )}
    </Stack>
  );
}
