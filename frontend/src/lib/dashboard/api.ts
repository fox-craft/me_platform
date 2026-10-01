import { apiGet, apiMutate, query } from "@/lib/api-client";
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
import type { Page } from "@/types/iam";

export interface ProjectSummaryParams {
  /** projects reporting under this program */
  programId?: string;
  projectId?: string;
  /** limit to these projects, e.g. one page of a list */
  projectIds?: string[];
}

/** An OutcomeFilter as a query string: one repeated param per value. */
export function filterQuery(filter: OutcomeFilter, extra: Record<string, string | undefined> = {}): string {
  const search = new URLSearchParams();
  Object.entries(filter).forEach(([key, value]) => {
    if (Array.isArray(value)) value.forEach((v) => search.append(key, String(v)));
    else if (value != null) search.set(key, String(value));
  });
  Object.entries(extra).forEach(([key, value]) => value && search.set(key, value));
  const s = search.toString();
  return s ? `?${s}` : "";
}

/**
 * Dashboard endpoints of the Spring Boot API (corev2/api/DashboardController), via the BFF.
 * List fields added to the summaries over time (projectIds, programIds, kpiIds) are defaulted to
 * [] here, so pages still render against a backend build that doesn't send them yet.
 */
export const dashboardApi = {
  /** Per KPI, one point per year or quarter; POST because the KPI list can be long (a read, not a change). */
  trends: (kpiIds: string[], filter: OutcomeFilter = {}, granularity: TrendGranularity = "YEARS") =>
    apiMutate<KpiTrend[]>("POST", "/v2/dashboard/trends", { kpiIds, filter, granularity }),
  /** One KPI at institution level and per program and project reporting it, with their status counts. */
  kpiDetail: (kpiId: string, filter: OutcomeFilter = {}) =>
    apiGet<KpiDetail>(`/v2/dashboard/kpis/${kpiId}/detail${filterQuery(filter)}`),
  /** One KPI's yearly values by disaggregate (sex, age group, …); [] when it has none the caller may see. */
  breakdowns: (kpiId: string, filter: OutcomeFilter = {}) =>
    apiGet<KpiBreakdown[]>(`/v2/dashboard/breakdowns${filterQuery({ ...filter, kpiId: [kpiId] })}`),
  /** The years, admin areas and disaggregates in the visible outcomes, within a program and/or project. */
  filterOptions: (scope: Pick<OutcomeFilter, "programId" | "projectId"> = {}) =>
    apiGet<FilterOptions>(`/v2/dashboard/filter-options${filterQuery(scope)}`),
  programSummaries: (filter: OutcomeFilter = {}) =>
    apiGet<ProgramSummary[]>(`/v2/dashboard/program-summaries${filterQuery(filter)}`).then((list) =>
      list.map((p) => ({ ...p, projectIds: p.projectIds ?? [], budgets: p.budgets ?? {} })),
    ),
  /** The params say which projects; they take the place of the filter's programs/projects. */
  projectSummaries: ({ programId, projectId, projectIds }: ProjectSummaryParams, filter: OutcomeFilter = {}) =>
    apiGet<ProjectSummary[]>(
      `/v2/dashboard/project-summaries${filterQuery(
        {
          ...filter,
          programId: programId ? [programId] : filter.programId,
          projectId: projectId ? [projectId] : filter.projectId,
        },
        { projectIds: projectIds?.join(",") },
      )}`,
    ).then((list) => list.map((p) => ({ ...p, programIds: p.programIds ?? [], kpiIds: p.kpiIds ?? [] }))),
  /** The project's Kobo dumps, newest first (needs data:view). */
  dataLogs: (projectId: string) =>
    apiGet<Page<DataLogSummary>>(`/v2/data-logs${query({ projectId, size: 200 })}`).then((p) => p.content),
};
