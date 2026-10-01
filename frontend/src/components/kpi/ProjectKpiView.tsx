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
  Typography,
} from "@mui/material";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import { StatusChip } from "@/components/common/StatusChip";
import { FilterBar } from "@/components/filters/FilterBar";
import { KpiPerformance, selectedTrend } from "./KpiPerformance";
import { KpiStatusStrip, countStatuses } from "./KpiStatusStrip";
import { formatNumber, headline, isPercentUnit, yearsLabel } from "./kpi-format";
import { useKpiOptions, useProgram } from "@/lib/framework/queries";
import { toOutcomeFilter, useDashboardFilters, wantedKpis } from "@/lib/dashboard/filters";
import { useKpiTrends, useProjectDataLogs, useProjectSummaries } from "@/lib/dashboard/queries";
import { usePermissions } from "@/lib/permissions";
import { AGGREGATION_LABELS, type Kpi } from "@/types/framework";
import { KPI_STATUS_LABELS, type DataLogSummary, type KpiTrend } from "@/types/dashboard";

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

function StatCard({ trend }: { trend: KpiTrend }) {
  const point = headline(trend);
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

/** Screen 3 — Project view: stat cards, KPI performance (table, trend, breakdown), provenance. */
export function ProjectKpiView({ programId, projectId }: { programId: string; projectId: string }) {
  const { has } = usePermissions();
  const { filters } = useDashboardFilters();
  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  const program = useProgram(programId);
  const scope = React.useMemo(() => ({ programId, projectId }), [programId, projectId]);
  const filter = React.useMemo(() => toOutcomeFilter(filters, scope), [filters, scope]);
  // the header keeps every KPI of the project, so the KPI filter can offer them all
  const summaryFilter = React.useMemo(() => ({ ...filter, kpiId: undefined }), [filter]);
  const summary = useProjectSummaries(scope, { select: (list) => list[0] ?? null }, summaryFilter);
  const project = summary.data;
  const shownKpiIds = React.useMemo(() => wantedKpis(project?.kpiIds ?? [], filters), [project?.kpiIds, filters]);
  // the project's own outcomes, for the KPIs it reports under this program
  const trends = useKpiTrends(shownKpiIds, filter, "YEARS");
  const rows = trends.data ?? [];
  const selected = selectedTrend(rows, selectedId);
  const definition = useKpiOptions<Kpi | undefined>({
    select: (all) => all.find((k) => k.id === selected?.kpiId),
    enabled: !!selected,
  });
  const canSeeData = has("data:view");
  const sources = useProjectDataLogs(projectId, { select: provenance, enabled: canSeeData });

  const loadingRows = summary.isLoading || (shownKpiIds.length > 0 && trends.isLoading);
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
            <Link component={NextLink} href={`/dashboard/programs/${programId}`} underline="hover" color="inherit">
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
          <FilterBar
            scope={scope}
            kpiIds={project.kpiIds}
          />
        )}
      </Stack>

      {error && <Alert severity="error">{error.message}</Alert>}
      {notFound && (
        <Alert severity="warning">
          This project doesn&apos;t report under this program, or you don&apos;t have access to it.
        </Alert>
      )}

      {/* Status strip */}
      {!notFound && <KpiStatusStrip counts={countStatuses(rows)} loading={loadingRows} />}

      {project && !loadingRows && rows.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          This project has no indicators under this program yet.
        </Typography>
      )}

      {rows.length > 0 && (
        <Grid container spacing={3}>
          <Grid size={{ xs: 12, md: 8 }}>
            <KpiPerformance
              title="Project KPIs"
              caption="computed from this project's own outcomes"
              trends={rows}
              emptyText="This project has no indicators under this program yet."
              filter={filter}
              selectedId={selectedId}
              onSelect={setSelectedId}
            />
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
