"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { dashboardApi, type ProjectSummaryParams } from "./api";
import { qk } from "@/lib/query/keys";
import type {
  DataLogSummary,
  FilterOptions,
  KpiBreakdown,
  KpiDetail,
  KpiTrend,
  OutcomeFilter,
  ProgramSummary,
  ProjectSummary,
  TrendGranularity,
} from "@/types/dashboard";

type Select<T, R> = { select?: (data: T) => R; enabled?: boolean };

/**
 * KPI trends for a dashboard (all KPIs, a program's, a project's). The trends endpoint is a POST
 * but only reads, so it is a query: cached per KPI set, filter and granularity. The KPI ids are
 * sorted so the same set always hits the same cache entry.
 */
export function useKpiTrends<R = KpiTrend[]>(
  kpiIds: string[],
  filter: OutcomeFilter = {},
  granularity: TrendGranularity = "YEARS",
  opts: Select<KpiTrend[], R> = {},
) {
  const ids = [...kpiIds].sort();
  return useQuery({
    queryKey: qk.dashboard.trends(ids, filter, granularity),
    queryFn: () => dashboardApi.trends(ids, filter, granularity),
    placeholderData: keepPreviousData,
    ...opts,
    enabled: ids.length > 0 && opts.enabled !== false,
  });
}

/** A KPI's disaggregate breakdowns over the outcomes matching the filter (its own disaggregate is ignored). */
export function useKpiBreakdowns<R = KpiBreakdown[]>(
  kpiId: string,
  filter: OutcomeFilter = {},
  opts: Select<KpiBreakdown[], R> = {},
) {
  return useQuery({
    queryKey: qk.dashboard.breakdowns(kpiId, filter),
    queryFn: () => dashboardApi.breakdowns(kpiId, filter),
    ...opts,
  });
}

/** One KPI across the institution, its programs and its projects (the compare page). */
export function useKpiDetail(kpiId: string | null, filter: OutcomeFilter = {}) {
  return useQuery<KpiDetail>({
    queryKey: qk.dashboard.kpiDetail(kpiId ?? "", filter),
    queryFn: () => dashboardApi.kpiDetail(kpiId!, filter),
    enabled: !!kpiId,
  });
}

/** The choices of the dashboard filters, within a program and/or project. */
export function useFilterOptions(scope: Pick<OutcomeFilter, "programId" | "projectId"> = {}) {
  return useQuery({
    queryKey: qk.dashboard.filterOptions(scope),
    queryFn: () => dashboardApi.filterOptions(scope),
    staleTime: 5 * 60_000,
  });
}

/** Project cards (programId), one project's header (projectId) or a page of projects (projectIds). */
export function useProjectSummaries<R = ProjectSummary[]>(
  params: ProjectSummaryParams,
  opts: Select<ProjectSummary[], R> = {},
  filter: OutcomeFilter = {},
) {
  return useQuery({
    queryKey: qk.dashboard.projectSummaries(params, filter),
    queryFn: () => dashboardApi.projectSummaries(params, filter),
    placeholderData: keepPreviousData,
    ...opts,
  });
}

/** The project's Kobo dumps; `select` e.g. to a provenance summary. */
export function useProjectDataLogs<R = DataLogSummary[]>(projectId: string, opts: Select<DataLogSummary[], R> = {}) {
  return useQuery({
    queryKey: qk.dashboard.dataLogs(projectId),
    queryFn: () => dashboardApi.dataLogs(projectId),
    ...opts,
  });
}

export function useProgramSummaries<R = ProgramSummary[]>(
  filter: OutcomeFilter = {},
  opts: Select<ProgramSummary[], R> = {},
) {
  return useQuery({
    queryKey: qk.dashboard.programSummaries(filter),
    queryFn: () => dashboardApi.programSummaries(filter),
    placeholderData: keepPreviousData,
    ...opts,
  });
}
