"use client";

import * as React from "react";
import { Alert, Grid, Stack } from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { FilterBar } from "@/components/filters/FilterBar";
import { DrillDownList } from "./DrillDownList";
import { KpiPerformance } from "./KpiPerformance";
import { KpiStatusStrip, countStatuses } from "./KpiStatusStrip";
import { yearsLabel, yearsWithData } from "./kpi-format";
import { useKpiOptions, useProjectOptions } from "@/lib/framework/queries";
import { toOutcomeFilter, useDashboardFilters, wantedKpis } from "@/lib/dashboard/filters";
import { useKpiTrends, useProgramSummaries } from "@/lib/dashboard/queries";
import type { Kpi } from "@/types/framework";
import type { KpiTrend } from "@/types/dashboard";

/** Screen 1 — Institution overview: status strip, KPI registry by category, program drill-down cards. */
export function InstitutionKpiOverview() {
  const { filters } = useDashboardFilters();
  const filter = React.useMemo(() => toOutcomeFilter(filters), [filters]);
  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  // the KPI registry and every KPI's yearly trend in one request
  const kpis = useKpiOptions<Kpi[]>({ select: (all) => all });
  const kpiIds = React.useMemo(
    () =>
      wantedKpis(
        (kpis.data ?? []).map((k) => k.id),
        filters,
      ),
    [kpis.data, filters],
  );
  const trends = useKpiTrends(kpiIds, filter, "YEARS");
  const rows = React.useMemo(() => trends.data ?? [], [trends.data]);
  const programs = useProgramSummaries(filter);
  const projectCount = useProjectOptions({ select: (all) => all.length });

  const years = React.useMemo(() => yearsWithData(rows), [rows]);
  const dataThrough = years[0];
  const categoryOf = React.useMemo(() => {
    const categories = new Map((kpis.data ?? []).map((k) => [k.id, k.category?.trim() || "Other"]));
    return (trend: KpiTrend) => categories.get(trend.kpiId) ?? "Other";
  }, [kpis.data]);

  const loadingRows = kpis.isLoading || (kpiIds.length > 0 && trends.isLoading);
  const error = kpis.error ?? trends.error;

  return (
    <Stack spacing={3}>
      {/* Header */}
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <PageHeader
          title="Institutional KPIs"
          description="Top-level indicators IITA reports against its institutional strategy."
        />
        <Stack sx={{ mb: 3, minWidth: 0 }}>
          <FilterBar />
        </Stack>
      </Stack>

      {error && <Alert severity="error">Could not load the KPIs: {error.message}</Alert>}

      {/* Status strip */}
      <KpiStatusStrip counts={countStatuses(rows)} loading={loadingRows} />

      <Grid container spacing={3}>
        {/* KPIs by category */}
        <Grid size={{ xs: 12, md: 8 }}>
          <KpiPerformance
            title="KPIs by category"
            caption="computed at institution level from the outcome data"
            trends={rows}
            loading={loadingRows}
            emptyText="No KPIs defined yet."
            filter={filter}
            selectedId={selectedId}
            onSelect={setSelectedId}
            categoryOf={categoryOf}
            collapsedCategories={2}
          />
        </Grid>

        {/* Programs — drill-down entry point */}
        <Grid size={{ xs: 12, md: 4 }}>
          <DrillDownList
            title="Programs"
            items={programs.data?.map((program) => ({
              id: program.programId,
              href: `/dashboard/programs/${program.programId}`,
              name: program.name,
              code: program.code,
              caption: `${program.projects} projects · ${program.kpis} KPIs · ${
                yearsLabel(program.firstYear, program.lastYear) ?? "no data yet"
              }`,
              onTrack: program.onTrack,
              atRisk: program.atRisk,
              offTrack: program.offTrack,
            }))}
            loading={programs.isLoading}
            error={programs.error}
            emptyText="No programs to show."
            note="Institution figures are computed at institution level from the outcome data — never by adding the program cards on this screen."
          />
        </Grid>
      </Grid>
    </Stack>
  );
}
