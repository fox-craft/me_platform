import { apiGet, apiMutate, query } from "@/lib/api-client";
import type {
  DataLogSummary,
  KpiTrend,
  OutcomeFilter,
  ProgramSummary,
  ProjectSummary,
  TrendGranularity,
} from "@/types/dashboard";
import type { Page } from "@/types/iam";

export interface ProjectSummaryParams {
  programId?: string;
  projectId?: string;
  /** limit to these projects, e.g. one page of a list */
  projectIds?: string[];
  year?: number;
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
  programSummaries: (year?: number) =>
    apiGet<ProgramSummary[]>(`/v2/dashboard/program-summaries${query({ year })}`).then((list) =>
      list.map((p) => ({ ...p, projectIds: p.projectIds ?? [] })),
    ),
  projectSummaries: ({ projectIds, ...params }: ProjectSummaryParams) =>
    apiGet<ProjectSummary[]>(
      `/v2/dashboard/project-summaries${query({ ...params, projectIds: projectIds?.join(",") })}`,
    ).then((list) => list.map((p) => ({ ...p, programIds: p.programIds ?? [], kpiIds: p.kpiIds ?? [] }))),
  /** The project's Kobo dumps, newest first (needs data:view). */
  dataLogs: (projectId: string) =>
    apiGet<Page<DataLogSummary>>(`/v2/data-logs${query({ projectId, size: 200 })}`).then((p) => p.content),
};
