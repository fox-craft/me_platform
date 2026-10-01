"use client";

import * as React from "react";
import {
  Alert,
  Card,
  Chip,
  Grid,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Typography,
} from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { FilterBar } from "@/components/filters/FilterBar";
import { ProgressBar } from "@/components/framework/shared";
import { CoverageAndStatus } from "./CoverageAndStatus";
import { DrillDownList } from "./DrillDownList";
import { KpiStatusDots } from "./KpiStatusDots";
import { StatStrip, type Stat } from "./StatCard";
import { yearsLabel } from "./kpi-format";
import { byCurrency, compactMoney, countriesOf, moneyStat } from "./portfolio";
import { toOutcomeFilter, useDashboardFilters } from "@/lib/dashboard/filters";
import { meanProgress } from "@/lib/dashboard/progress";
import { useProjectSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries, useProgramOptions } from "@/lib/framework/queries";
import type { ProjectSummary } from "@/types/dashboard";
import { PROJECT_STATUS_LABELS } from "@/types/framework";

/** A project's duration: its own years, else its years with data. */
const duration = (p: ProjectSummary) =>
  yearsLabel(p.startYear ?? p.endYear, p.endYear) ?? yearsLabel(p.firstYear, p.lastYear);

const NO_SCOPE = {};
const ROWS_PER_PAGE = [10, 25, 50];

/**
 * Projects overview: headline figures across the projects, each project's details and
 * performance, the coverage and KPI status split of the selected one, and the drill-down into
 * each project's dashboard. From the project summaries (filtered like the other dashboards)
 * and the projects' activity summaries.
 */
export function ProjectsDashboard() {
  const { filters } = useDashboardFilters();
  const filter = React.useMemo(() => toOutcomeFilter(filters), [filters]);
  const [selectedId, setSelectedId] = React.useState<string | null>(null);
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(ROWS_PER_PAGE[0]);

  const projects = useProjectSummaries(NO_SCOPE, {}, filter);
  const rows = React.useMemo(() => projects.data ?? [], [projects.data]);
  const ids = React.useMemo(() => rows.map((p) => p.projectId).sort(), [rows]);
  const activities = useActivitySummaries(ids);
  const programCodes = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((p) => [p.id, p.code])) as Record<string, string>,
  });
  const selected = rows.find((p) => p.projectId === selectedId) ?? rows[0];
  // a filter change can leave fewer pages than the one shown
  const lastPage = Math.max(0, Math.ceil(rows.length / size) - 1);
  const shownPage = Math.min(page, lastPage);
  const pageRows = rows.slice(shownPage * size, shownPage * size + size);

  const stats: Stat[] = React.useMemo(() => {
    const countries = countriesOf(rows);
    const progress = meanProgress(ids, activities.data);
    const grant = moneyStat(
      byCurrency(rows.map((p) => ({ currency: p.currency, amount: p.budget }))),
      "no project budgets recorded",
    );
    const withActivityBudget = rows.filter((p) => (activities.data?.[p.projectId]?.budget ?? 0) > 0);
    const spent = byCurrency(
      withActivityBudget.map((p) => ({ currency: p.currency, amount: activities.data?.[p.projectId]?.spent })),
    );
    const planned = byCurrency(
      withActivityBudget.map((p) => ({ currency: p.currency, amount: activities.data?.[p.projectId]?.budget })),
    );
    const spend = moneyStat(spent, "no activity budgets recorded");
    // the share is only meaningful within one currency: the one shown
    const plannedInMain = planned.find(([currency]) => currency === spent[0]?.[0])?.[1];
    const by = (status: string) => rows.filter((p) => p.projectStatus === status).length;
    return [
      { label: "Projects", value: rows.length, caption: `under ${new Set(rows.flatMap((p) => p.programIds)).size} programs` },
      {
        label: "Active projects",
        value: by("ACTIVE"),
        caption: `${by("COMPLETED")} completed · ${by("PLANNED")} planned · ${rows.filter((p) => !p.projectStatus).length} without a status`,
      },
      { label: "Total grant value", value: grant.value, caption: grant.caption ?? "sum of the projects' budgets" },
      {
        label: "Spent",
        value: spend.value,
        caption:
          spent.length && plannedInMain
            ? `${Math.round((spent[0][1] / plannedInMain) * 100)}% of the activity budgets${spend.caption ? `; ${spend.caption}` : ""}`
            : spend.caption,
      },
      {
        label: "Activity progress",
        value: progress.progress != null ? `${Math.round(progress.progress)}%` : "—",
        caption: progress.withActivities
          ? `mean of ${progress.withActivities} projects with activities`
          : "no activities recorded",
      },
      {
        label: "Countries covered",
        value: countries.length,
        caption: countries.length ? countries.slice(0, 3).join(", ") + (countries.length > 3 ? "…" : "") : "none recorded",
      },
    ];
  }, [rows, ids, activities.data]);

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <PageHeader title="Projects" description="IITA's projects: their funding, progress, coverage and KPI status." />
        <Stack sx={{ mb: 3, minWidth: 0 }}>
          <FilterBar />
        </Stack>
      </Stack>

      {projects.error && <Alert severity="error">Could not load the projects: {projects.error.message}</Alert>}

      <StatStrip stats={stats} loading={projects.isLoading} />

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 8 }}>
          <Stack spacing={3}>
            <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
              <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                  Projects performance
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  select a project to see its coverage and KPI status
                </Typography>
              </Stack>
              {projects.isLoading ? (
                <Stack spacing={1}>
                  {Array.from({ length: 5 }, (_, i) => (
                    <Skeleton key={i} height={36} />
                  ))}
                </Stack>
              ) : rows.length === 0 ? (
                <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
                  No projects to show.
                </Typography>
              ) : (
                <>
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Project</TableCell>
                          <TableCell>Programs</TableCell>
                          <TableCell>Duration</TableCell>
                          <TableCell>Status</TableCell>
                          <TableCell>KPIs</TableCell>
                          <TableCell align="right">Budget</TableCell>
                          <TableCell sx={{ width: 150 }}>Progress</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {pageRows.map((project) => {
                          const a = activities.data?.[project.projectId];
                          return (
                            <TableRow
                              key={project.projectId}
                              hover
                              selected={project.projectId === selected?.projectId}
                              onClick={() => setSelectedId(project.projectId)}
                              sx={{ cursor: "pointer" }}
                            >
                              <TableCell sx={{ maxWidth: 260 }}>
                                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                                  {project.name}
                                </Typography>
                                <Typography variant="caption" color="text.secondary">
                                  {[project.code, project.manager?.name].filter(Boolean).join(" · ")}
                                </Typography>
                              </TableCell>
                              <TableCell>
                                <Stack direction="row" sx={{ gap: 0.5, flexWrap: "wrap" }}>
                                  {project.programIds.map((id) => (
                                    <Chip
                                      key={id}
                                      size="small"
                                      variant="outlined"
                                      label={programCodes.data?.[id] ?? "…"}
                                    />
                                  ))}
                                </Stack>
                              </TableCell>
                              <TableCell sx={{ whiteSpace: "nowrap" }}>{duration(project) ?? "—"}</TableCell>
                              <TableCell sx={{ whiteSpace: "nowrap" }}>
                                {project.projectStatus ? PROJECT_STATUS_LABELS[project.projectStatus] : "—"}
                              </TableCell>
                              <TableCell>
                                <Stack spacing={0.25}>
                                  <Typography variant="caption" color="text.secondary">
                                    {project.kpiIds.length} KPIs
                                  </Typography>
                                  <KpiStatusDots
                                    onTrack={project.onTrack}
                                    atRisk={project.atRisk}
                                    offTrack={project.offTrack}
                                  />
                                </Stack>
                              </TableCell>
                              <TableCell align="right" className="tabular-nums" sx={{ whiteSpace: "nowrap" }}>
                                {project.budget != null ? compactMoney(project.budget, project.currency) : "—"}
                              </TableCell>
                              <TableCell>
                                {a?.activities ? (
                                  <ProgressBar value={a.progress} width={120} />
                                ) : (
                                  <Typography variant="caption" color="text.secondary">
                                    no activities
                                  </Typography>
                                )}
                              </TableCell>
                            </TableRow>
                          );
                        })}
                      </TableBody>
                    </Table>
                  </TableContainer>
                  <TablePagination
                    component="div"
                    count={rows.length}
                    page={shownPage}
                    rowsPerPage={size}
                    onPageChange={(_, p) => setPage(p)}
                    onRowsPerPageChange={(e) => {
                      setSize(parseInt(e.target.value, 10));
                      setPage(0);
                    }}
                    rowsPerPageOptions={ROWS_PER_PAGE}
                    labelRowsPerPage="Projects per page"
                    labelDisplayedRows={({ from, to, count }) => `Displaying ${from}–${to} out of ${count}`}
                  />
                </>
              )}
            </Card>

            {selected && (
              <CoverageAndStatus
                title={`${selected.code} — ${selected.name}`}
                areas={selected.areas}
                counts={selected}
              />
            )}
          </Stack>
        </Grid>

        <Grid size={{ xs: 12, md: 4 }}>
          <DrillDownList
            title="Projects"
            // a project's dashboard lives under a program: the first it reports under
            items={projects.data
              ?.filter((project) => project.programIds.length > 0)
              .map((project) => ({
                id: project.projectId,
                href: `/dashboard/programs/${project.programIds[0]}/${project.projectId}`,
                name: project.name,
                code: project.code,
                caption: `${project.kpiIds.length} KPIs · ${duration(project) ?? "no data yet"}`,
                onTrack: project.onTrack,
                atRisk: project.atRisk,
                offTrack: project.offTrack,
              }))}
            loading={projects.isLoading}
            emptyText="No projects to show."
            note="Each project's figures come from its own outcomes. A project reporting under several programs opens under the first."
          />
        </Grid>
      </Grid>
    </Stack>
  );
}
