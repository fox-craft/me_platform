"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { dashboardApi, type ProjectSummaryParams } from "./api";
import { qk } from "@/lib/query/keys";
import type {
  DataLogSummary,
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

/** Project cards (programId) or one project's header (projectId). */
export function useProjectSummaries<R = ProjectSummary[]>(
  params: ProjectSummaryParams,
  opts: Select<ProjectSummary[], R> = {},
) {
  return useQuery({
    queryKey: qk.dashboard.projectSummaries(params),
    queryFn: () => dashboardApi.projectSummaries(params),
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

export function useProgramSummaries<R = ProgramSummary[]>(year?: number, opts: Select<ProgramSummary[], R> = {}) {
  return useQuery({
    queryKey: qk.dashboard.programSummaries(year ?? null),
    queryFn: () => dashboardApi.programSummaries(year),
    placeholderData: keepPreviousData,
    ...opts,
  });
}
