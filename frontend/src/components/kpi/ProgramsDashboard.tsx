"use client";

import * as React from "react";
import {
  Alert,
  Card,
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
import { CoverageAndStatus } from "./CoverageAndStatus";
import { DrillDownList } from "./DrillDownList";
import { KpiStatusDots } from "./KpiStatusDots";
import { StatStrip, type Stat } from "./StatCard";
import { yearsLabel } from "./kpi-format";
import {
  compactMoney,
  countriesOf,
  moneyStat,
  onTrackShare,
} from "./portfolio";
import { toOutcomeFilter, useDashboardFilters } from "@/lib/dashboard/filters";
import { meanProgress } from "@/lib/dashboard/progress";
import { useProgramSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries } from "@/lib/framework/queries";
import type { ProgramSummary } from "@/types/dashboard";

/** A program's duration: its projects' years, else its years with data. */
const duration = (p: ProgramSummary) =>
  yearsLabel(p.startYear ?? p.endYear, p.endYear) ??
  yearsLabel(p.firstYear, p.lastYear);

const budgetsOf = (p: ProgramSummary) =>
  Object.entries(p.budgets).sort((a, b) => b[1] - a[1]);

const ROWS_PER_PAGE = [10, 25, 50];

/**
 * Programs overview: headline figures across the programs, each program's details and KPI
 * performance, the coverage and KPI status split of the selected one, and the drill-down into
 * each program's dashboard. All from the program summaries (filtered like the other dashboards).
 */
export function ProgramsDashboard() {
  const { filters } = useDashboardFilters();
  const filter = React.useMemo(() => toOutcomeFilter(filters), [filters]);
  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  const programs = useProgramSummaries(filter);
  const rows = React.useMemo(() => programs.data ?? [], [programs.data]);
  const projectIds = React.useMemo(
    () => [...new Set(rows.flatMap((p) => p.projectIds))].sort(),
    [rows],
  );
  const activities = useActivitySummaries(projectIds);
  const selected = rows.find((p) => p.programId === selectedId) ?? rows[0];
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(ROWS_PER_PAGE[0]);
  // a filter change can leave fewer pages than the one shown
  const shownPage = Math.min(
    page,
    Math.max(0, Math.ceil(rows.length / size) - 1),
  );
  const pageRows = rows.slice(shownPage * size, shownPage * size + size);

  const stats: Stat[] = React.useMemo(() => {
    // projects and countries are counted once; budgets are summed per program, so a project
    // reporting under two programs adds to both
    const countries = countriesOf(rows);
    const progress = meanProgress(projectIds, activities.data);
    const totals = new Map<string, number>();
    rows.forEach((p) =>
      Object.entries(p.budgets).forEach(([c, a]) =>
        totals.set(c, (totals.get(c) ?? 0) + a),
      ),
    );
    const grant = moneyStat(
      [...totals.entries()].sort((a, b) => b[1] - a[1]),
      "no project budgets recorded",
    );
    return [
      {
        label: "Programs",
        value: rows.length,
        caption: `${rows.filter((p) => p.projects > 0).length} with projects`,
      },
      {
        label: "Projects",
        value: projectIds.length,
        caption: "reporting KPIs under a program",
      },
      {
        label: "Total grant value",
        value: grant.value,
        caption: grant.caption ?? "sum of the programs' project budgets",
      },
      {
        label: "Program KPIs",
        value: rows.reduce((sum, p) => sum + p.kpis, 0),
        caption: onTrackShare(rows) ?? "none with a target yet",
      },
      {
        label: "Countries covered",
        value: countries.length,
        caption: countries.length
          ? countries.slice(0, 3).join(", ") + (countries.length > 3 ? "…" : "")
          : "none recorded",
      },
      {
        label: "Activity progress",
        value:
          progress.progress != null ? `${Math.round(progress.progress)}%` : "—",
        caption: progress.withActivities
          ? `mean of ${progress.withActivities} projects with activities`
          : "no activities recorded",
      },
    ];
  }, [rows, projectIds, activities.data]);

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <PageHeader
          title="Programs"
          description="IITA's programs: their projects, funding, coverage and KPI status."
        />
        <Stack sx={{ mb: 3, minWidth: 0 }}>
          <FilterBar />
        </Stack>
      </Stack>

      {programs.error && (
        <Alert severity="error">
          Could not load the programs: {programs.error.message}
        </Alert>
      )}

      <StatStrip stats={stats} loading={programs.isLoading} />

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 8 }}>
          <Stack spacing={3}>
            <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
              <Stack
                direction="row"
                sx={{
                  mb: 1,
                  justifyContent: "space-between",
                  alignItems: "baseline",
                }}
              >
                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                  Programs performance
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  select a program to see its coverage and KPI status
                </Typography>
              </Stack>
              {programs.isLoading ? (
                <Stack spacing={1}>
                  {Array.from({ length: 5 }, (_, i) => (
                    <Skeleton key={i} height={36} />
                  ))}
                </Stack>
              ) : rows.length === 0 ? (
                <Typography
                  variant="body2"
                  color="text.secondary"
                  sx={{ py: 2 }}
                >
                  No programs to show.
                </Typography>
              ) : (
                <>
                  <TableContainer>
                    <Table size="small">
                      <TableHead>
                        <TableRow>
                          <TableCell>Code</TableCell>
                          <TableCell>Program</TableCell>
                          <TableCell>Duration</TableCell>
                          <TableCell align="right">Projects</TableCell>
                          <TableCell align="right">KPIs</TableCell>
                          <TableCell>KPI status</TableCell>
                          <TableCell align="right">Grant value</TableCell>
                        </TableRow>
                      </TableHead>
                      <TableBody>
                        {pageRows.map((program) => {
                          const budgets = budgetsOf(program);
                          return (
                            <TableRow
                              key={program.programId}
                              hover
                              selected={
                                program.programId === selected?.programId
                              }
                              onClick={() => setSelectedId(program.programId)}
                              sx={{ cursor: "pointer" }}
                            >
                              <TableCell sx={{ whiteSpace: "nowrap" }}>
                                <Typography
                                  variant="caption"
                                  color="text.secondary"
                                >
                                  {program.code}
                                </Typography>
                              </TableCell>
                              <TableCell sx={{ maxWidth: 280 }}>
                                <Typography
                                  variant="body2"
                                  sx={{ fontWeight: 600 }}
                                >
                                  {program.name}
                                </Typography>
                              </TableCell>
                              <TableCell sx={{ whiteSpace: "nowrap" }}>
                                {duration(program) ?? "—"}
                              </TableCell>
                              <TableCell align="right" className="tabular-nums">
                                {program.projects}
                              </TableCell>
                              <TableCell align="right" className="tabular-nums">
                                {program.kpis}
                              </TableCell>
                              <TableCell>
                                <KpiStatusDots
                                  onTrack={program.onTrack}
                                  atRisk={program.atRisk}
                                  offTrack={program.offTrack}
                                />
                              </TableCell>
                              <TableCell
                                align="right"
                                className="tabular-nums"
                                sx={{ whiteSpace: "nowrap" }}
                              >
                                {budgets.length
                                  ? budgets.map(([currency, amount]) => (
                                      <Typography
                                        key={currency}
                                        variant="body2"
                                        sx={{ display: "block" }}
                                      >
                                        {compactMoney(amount, currency)}
                                      </Typography>
                                    ))
                                  : "—"}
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
                    labelRowsPerPage="Programs per page"
                    labelDisplayedRows={({ from, to, count }) =>
                      `Displaying ${from}–${to} out of ${count}`
                    }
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
            title="Programs"
            items={programs.data?.map((program) => ({
              id: program.programId,
              href: `/dashboard/programs/${program.programId}`,
              name: program.name,
              code: program.code,
              caption: `${program.projects} projects · ${program.kpis} KPIs · ${duration(program) ?? "no data yet"}`,
              onTrack: program.onTrack,
              atRisk: program.atRisk,
              offTrack: program.offTrack,
            }))}
            loading={programs.isLoading}
            emptyText="No programs to show."
            note="A project reporting under two programs appears in both, so its budget counts towards each program's grant value and twice in the total; the project and country counts above count it once."
          />
        </Grid>
      </Grid>
    </Stack>
  );
}
