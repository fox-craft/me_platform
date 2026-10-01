"use client";

import * as React from "react";
import { Alert, Grid, Skeleton, Stack, Typography } from "@mui/material";
import { FilterBar } from "@/components/filters/FilterBar";
import { DrillDownList } from "./DrillDownList";
import { KpiPerformance } from "./KpiPerformance";
import { KpiStatusStrip, countStatuses } from "./KpiStatusStrip";
import { yearsLabel, yearsWithData } from "./kpi-format";
import { useProgram, useProgramKpis } from "@/lib/framework/queries";
import { toOutcomeFilter, useDashboardFilters, wantedKpis } from "@/lib/dashboard/filters";
import { useKpiTrends, useProjectSummaries } from "@/lib/dashboard/queries";

/** Screen 2 — Program view: program-level KPI table, featured trend chart, project drill-down cards. */
export function ProgramKpiView({ programId }: { programId: string }) {
  const { filters } = useDashboardFilters();
  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  const program = useProgram(programId);
  const scope = React.useMemo(() => ({ programId }), [programId]);
  const filter = React.useMemo(() => toOutcomeFilter(filters, scope), [filters, scope]);
  const kpiIds = useProgramKpis(programId, { select: (links) => links.map((l) => l.kpi.id) });
  // the program's own outcomes: computed at program level, never summed from project cards
  const shownKpiIds = React.useMemo(() => wantedKpis(kpiIds.data ?? [], filters), [kpiIds.data, filters]);
  const trends = useKpiTrends(shownKpiIds, filter, "YEARS");
  const projects = useProjectSummaries(scope, {}, filter);

  const years = React.useMemo(() => yearsWithData(trends.data), [trends.data]);
  const rows = trends.data ?? [];
  const loadingRows = kpiIds.isLoading || (shownKpiIds.length > 0 && trends.isLoading);
  const error = program.error ?? kpiIds.error ?? trends.error;

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <Stack spacing={0.25}>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            {program.data?.name ?? <Skeleton width={320} />}
          </Typography>
          {program.data?.summary && (
            <Typography variant="body2" color="text.secondary">
              {program.data.summary}
            </Typography>
          )}
        </Stack>
        <FilterBar
          scope={scope}
          kpiIds={kpiIds.data}
        />
      </Stack>

      {error && <Alert severity="error">{error.message}</Alert>}

      {/* Status strip */}
      <KpiStatusStrip counts={countStatuses(rows)} loading={loadingRows} />

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 8 }}>
          <KpiPerformance
            title="Program KPIs"
            caption="computed at program level from its own outcomes"
            trends={rows}
            loading={loadingRows}
            emptyText="No KPIs are linked to this program yet."
            filter={filter}
            selectedId={selectedId}
            onSelect={setSelectedId}
          />
        </Grid>

        <Grid size={{ xs: 12, md: 4 }}>
          <DrillDownList
            title="Projects"
            items={projects.data?.map((project) => ({
              id: project.projectId,
              href: `/dashboard/programs/${programId}/${project.projectId}`,
              name: project.name,
              code: project.code,
              caption: `${project.kpiIds.length} KPIs · ${
                yearsLabel(project.firstYear, project.lastYear) ?? "no data yet"
              }`,
              onTrack: project.onTrack,
              atRisk: project.atRisk,
              offTrack: project.offTrack,
            }))}
            loading={projects.isLoading}
            error={projects.error}
            emptyText="No projects report under this program yet."
            note="Program figures come from the program's own outcomes. The project cards do not sum to the program figure — by design."
          />
        </Grid>
      </Grid>
    </Stack>
  );
}
