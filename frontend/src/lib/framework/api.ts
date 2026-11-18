import { apiGet, apiMutate, query } from "@/lib/api-client";
import type { Page } from "@/types/iam";
import type {
  Activity,
  ActivityRequest,
  ActivitySummary,
  Kpi,
  MinimalUser,
  KpiRequest,
  Program,
  ProgramKpi,
  ProgramRequest,
  Project,
  ProjectKpi,
  ProjectKpiRequest,
  ProjectRequest,
  TargetBaseline,
  TargetBaselineRequest,
} from "@/types/framework";

export interface ListParams {
  search?: string;
  page?: number;
  size?: number;
}

const list = (params: ListParams) => query({ search: params.search, page: params.page, size: params.size });

/** M&E framework endpoints of the Spring Boot API (corev2/api/*Controller), via the BFF. */
export const frameworkApi = {
  // ---- KPIs ----
  kpis: (params: ListParams) => apiGet<Page<Kpi>>(`/v2/kpis${list(params)}`),
  createKpi: (body: KpiRequest) => apiMutate<Kpi>("POST", "/v2/kpis", body),
  updateKpi: (id: string, body: KpiRequest) => apiMutate<Kpi>("PUT", `/v2/kpis/${id}`, body),
  deleteKpi: (id: string) => apiMutate<void>("DELETE", `/v2/kpis/${id}`),

  // ---- programs & their KPIs ----
  programs: (params: ListParams) => apiGet<Page<Program>>(`/v2/programs${list(params)}`),
  program: (id: string) => apiGet<Program>(`/v2/programs/${id}`),
  createProgram: (body: ProgramRequest) => apiMutate<Program>("POST", "/v2/programs", body),
  updateProgram: (id: string, body: ProgramRequest) => apiMutate<Program>("PUT", `/v2/programs/${id}`, body),
  deleteProgram: (id: string) => apiMutate<void>("DELETE", `/v2/programs/${id}`),
  programKpis: (programId: string) =>
    apiGet<Page<ProgramKpi>>(`/v2/program-kpis${query({ programId, size: 500 })}`).then((p) => p.content),
  linkKpi: (programId: string, kpiId: string) =>
    apiMutate<ProgramKpi>("POST", "/v2/program-kpis", { programId, kpiId }),
  unlinkKpi: (programKpiId: string) => apiMutate<void>("DELETE", `/v2/program-kpis/${programKpiId}`),

  // ---- projects ----
  projects: (params: ListParams) => apiGet<Page<Project>>(`/v2/projects${list(params)}`),
  project: (id: string) => apiGet<Project>(`/v2/projects/${id}`),
  createProject: (body: ProjectRequest) => apiMutate<Project>("POST", "/v2/projects", body),
  updateProject: (id: string, body: ProjectRequest) => apiMutate<Project>("PUT", `/v2/projects/${id}`, body),
  deleteProject: (id: string) => apiMutate<void>("DELETE", `/v2/projects/${id}`),

  // ---- project indicators (ProjectKpi) ----
  projectKpis: (projectId: string) =>
    apiGet<Page<ProjectKpi>>(`/v2/project-kpis${query({ projectId, size: 500 })}`).then((p) => p.content),
  createProjectKpi: (body: ProjectKpiRequest) => apiMutate<ProjectKpi>("POST", "/v2/project-kpis", body),
  updateProjectKpi: (id: string, body: ProjectKpiRequest) =>
    apiMutate<ProjectKpi>("PUT", `/v2/project-kpis/${id}`, body),
  deleteProjectKpi: (id: string) => apiMutate<void>("DELETE", `/v2/project-kpis/${id}`),

  // ---- targets & baselines ----
  /** A project indicator's rows, or (projectId null) the KPI's institution-level rows. */
  targetsBaselines: (projectId: string | null, kpiId: string) =>
    apiGet<Page<TargetBaseline>>(
      `/v2/targets-baselines${query(
        projectId ? { projectId, kpiId, size: 200 } : { institutional: true, kpiId, size: 200 },
      )}`,
    ).then(
      (p) => p.content,
    ),
  createTargetBaseline: (body: TargetBaselineRequest) =>
    apiMutate<TargetBaseline>("POST", "/v2/targets-baselines", body),
  updateTargetBaseline: (id: string, body: TargetBaselineRequest) =>
    apiMutate<TargetBaseline>("PUT", `/v2/targets-baselines/${id}`, body),
  deleteTargetBaseline: (id: string) => apiMutate<void>("DELETE", `/v2/targets-baselines/${id}`),

  /** The users a project manager or activity staff can be picked from (needs a projects edit permission). */
  userOptions: () => apiGet<MinimalUser[]>("/v2/users/options"),

  // ---- project activities ----
  activities: (projectId: string) => apiGet<Activity[]>(`/v2/projects/${projectId}/activities`).then((list) =>
      list.map((a) => ({ ...a, assignedStaff: a.assignedStaff ?? [] })),
    ),
  activitySummary: (projectId: string) => apiGet<ActivitySummary>(`/v2/projects/${projectId}/activities/summary`),
  activitySummaries: (projectIds: string[]) =>
    projectIds.length
      ? apiGet<Record<string, ActivitySummary>>(`/v2/projects/activity-summaries?ids=${projectIds.join(",")}`)
      : Promise.resolve<Record<string, ActivitySummary>>({}),
  createActivity: (projectId: string, body: ActivityRequest) =>
    apiMutate<Activity>("POST", `/v2/projects/${projectId}/activities`, body),
  updateActivity: (id: string, body: ActivityRequest) => apiMutate<Activity>("PUT", `/v2/activities/${id}`, body),
  deleteActivity: (id: string) => apiMutate<void>("DELETE", `/v2/activities/${id}`),
};
