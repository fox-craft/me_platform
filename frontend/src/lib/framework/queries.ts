"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { frameworkApi, type ListParams } from "./api";
import { qk } from "@/lib/query/keys";
import { useApiMutation } from "@/lib/query/mutation";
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
  Ref,
  TargetBaseline,
  TargetBaselineRequest,
} from "@/types/framework";

/**
 * TanStack Query hooks for the M&E framework. Every read hook takes an optional `select`,
 * so components derive what they render (rows, options, lookups) from the shared cache
 * entry; mutations invalidate the branches they affect.
 */

type Select<T, R> = { select?: (data: T) => R; enabled?: boolean };

/** Large pages for dropdowns: KPIs, programs and projects number in the hundreds at most. */
const OPTIONS_PAGE = { size: 1000 };
const toRef = ({ id, code, name }: Ref): Ref => ({ id, code, name });

// ---------------------------------------------------------------- KPIs

export function useKpis<R = Page<Kpi>>(params: ListParams, opts: Select<Page<Kpi>, R> = {}) {
  return useQuery({
    queryKey: qk.kpis.list(params),
    queryFn: () => frameworkApi.kpis(params),
    placeholderData: keepPreviousData,
    ...opts,
  });
}

/** Every KPI, for pickers; `select` defaults to id/code/name refs. */
export function useKpiOptions<R = Ref[]>(opts: Select<Kpi[], R> = {}) {
  return useQuery({
    queryKey: qk.kpis.options(),
    queryFn: () => frameworkApi.kpis(OPTIONS_PAGE).then((p) => p.content),
    select: opts.select ?? ((kpis: Kpi[]) => kpis.map(toRef) as R),
    enabled: opts.enabled,
  });
}

export function useSaveKpi() {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: KpiRequest }) =>
      id ? frameworkApi.updateKpi(id, body) : frameworkApi.createKpi(body),
    // the dashboards show the KPI's name, unit and method too
    invalidate: [qk.kpis.all, qk.dashboard.all],
    success: (kpi: Kpi, { id }) => `KPI ${kpi.code} ${id ? "updated" : "created"}`,
    silentError: true,
  });
}

export function useDeleteKpi() {
  return useApiMutation({
    mutationFn: (kpi: Kpi) => frameworkApi.deleteKpi(kpi.id),
    invalidate: [qk.kpis.all],
    success: (_, kpi) => `KPI ${kpi.code} deleted`,
  });
}

// ---------------------------------------------------------------- programs

export function usePrograms<R = Page<Program>>(params: ListParams, opts: Select<Page<Program>, R> = {}) {
  return useQuery({
    queryKey: qk.programs.list(params),
    queryFn: () => frameworkApi.programs(params),
    placeholderData: keepPreviousData,
    ...opts,
  });
}

export function useProgramOptions<R = Ref[]>(opts: Select<Program[], R> = {}) {
  return useQuery({
    queryKey: qk.programs.options(),
    queryFn: () => frameworkApi.programs(OPTIONS_PAGE).then((p) => p.content),
    select: opts.select ?? ((programs: Program[]) => programs.map(toRef) as R),
    enabled: opts.enabled,
  });
}

export function useProgram<R = Program>(id: string, opts: Select<Program, R> = {}) {
  return useQuery({ queryKey: qk.programs.detail(id), queryFn: () => frameworkApi.program(id), ...opts });
}

export function useSaveProgram() {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: ProgramRequest }) =>
      id ? frameworkApi.updateProgram(id, body) : frameworkApi.createProgram(body),
    invalidate: [qk.programs.all],
    success: (p: Program, { id }) => `Program ${p.code} ${id ? "updated" : "created"}`,
    silentError: true,
  });
}

export function useDeleteProgram() {
  return useApiMutation({
    mutationFn: (program: Program) => frameworkApi.deleteProgram(program.id),
    invalidate: [qk.programs.all, qk.programKpis.all],
    success: (_, p) => `Program ${p.code} deleted`,
  });
}

export function useProgramKpis<R = ProgramKpi[]>(programId: string | undefined, opts: Select<ProgramKpi[], R> = {}) {
  return useQuery({
    queryKey: qk.programKpis.byProgram(programId ?? ""),
    queryFn: () => frameworkApi.programKpis(programId!),
    ...opts,
    enabled: !!programId && opts.enabled !== false,
  });
}

export function useLinkProgramKpi() {
  return useApiMutation({
    mutationFn: ({ programId, kpiId }: { programId: string; kpiId: string }) => frameworkApi.linkKpi(programId, kpiId),
    invalidate: [qk.programKpis.all],
    success: (link: ProgramKpi) => `${link.kpi.code} linked to ${link.program.code}`,
  });
}

export function useUnlinkProgramKpi() {
  return useApiMutation({
    mutationFn: (link: ProgramKpi) => frameworkApi.unlinkKpi(link.id),
    invalidate: [qk.programKpis.all],
    success: (_, link) => `${link.kpi.code} removed from ${link.program.code}`,
  });
}

// ---------------------------------------------------------------- projects

export function useProjects<R = Page<Project>>(params: ListParams, opts: Select<Page<Project>, R> = {}) {
  return useQuery({
    queryKey: qk.projects.list(params),
    queryFn: () => frameworkApi.projects(params),
    placeholderData: keepPreviousData,
    ...opts,
  });
}

export function useProjectOptions<R = Ref[]>(opts: Select<Project[], R> = {}) {
  return useQuery({
    queryKey: qk.projects.options(),
    queryFn: () => frameworkApi.projects(OPTIONS_PAGE).then((p) => p.content),
    select: opts.select ?? ((projects: Project[]) => projects.map(toRef) as R),
    enabled: opts.enabled,
  });
}

export function useProject<R = Project>(id: string, opts: Select<Project, R> = {}) {
  return useQuery({ queryKey: qk.projects.detail(id), queryFn: () => frameworkApi.project(id), ...opts });
}

export function useSaveProject() {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: ProjectRequest }) =>
      id ? frameworkApi.updateProject(id, body) : frameworkApi.createProject(body),
    invalidate: [qk.projects.all],
    success: (p: Project, { id }) => `Project ${p.code} ${id ? "updated" : "created"}`,
    silentError: true,
  });
}

export function useDeleteProject() {
  return useApiMutation({
    mutationFn: (project: Project) => frameworkApi.deleteProject(project.id),
    invalidate: [qk.projects.all, qk.activities.all, qk.projectKpis.all],
    success: (_, p) => `Project ${p.code} deleted`,
  });
}

// ---------------------------------------------------------------- project indicators

export function useProjectKpis<R = ProjectKpi[]>(projectId: string, opts: Select<ProjectKpi[], R> = {}) {
  return useQuery({
    queryKey: qk.projectKpis.byProject(projectId),
    queryFn: () => frameworkApi.projectKpis(projectId),
    ...opts,
  });
}

export function useSaveProjectKpi() {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: ProjectKpiRequest }) =>
      id ? frameworkApi.updateProjectKpi(id, body) : frameworkApi.createProjectKpi(body),
    invalidate: [qk.projectKpis.all],
    success: (pk: ProjectKpi, { id }) => `Indicator ${pk.kpi.code} ${id ? "updated" : "added"}`,
    silentError: true,
  });
}

export function useDeleteProjectKpi() {
  return useApiMutation({
    mutationFn: (pk: ProjectKpi) => frameworkApi.deleteProjectKpi(pk.id),
    invalidate: [qk.projectKpis.all],
    success: (_, pk) => `Indicator ${pk.kpi.code} removed`,
  });
}

// ---------------------------------------------------------------- targets & baselines

/** `projectId` null = the KPI's institution-level targets and baselines (no program or project). */
export function useTargetsBaselines(projectId: string | null, kpiId: string, enabled = true) {
  return useQuery({
    queryKey: qk.targetsBaselines.byIndicator(projectId, kpiId),
    queryFn: () => frameworkApi.targetsBaselines(projectId, kpiId),
    enabled: enabled && !!kpiId,
  });
}

export function useSaveTargetBaseline() {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: TargetBaselineRequest }) =>
      id ? frameworkApi.updateTargetBaseline(id, body) : frameworkApi.createTargetBaseline(body),
    invalidate: [qk.targetsBaselines.all, qk.dashboard.all],
    success: (t: TargetBaseline, { id }) =>
      `${t.type === "TARGET" ? "Target" : "Baseline"} ${id ? "updated" : "added"}`,
    silentError: true,
  });
}

export function useDeleteTargetBaseline() {
  return useApiMutation({
    mutationFn: (t: TargetBaseline) => frameworkApi.deleteTargetBaseline(t.id),
    invalidate: [qk.targetsBaselines.all, qk.dashboard.all],
    success: (_, t) => `${t.type === "TARGET" ? "Target" : "Baseline"} removed`,
  });
}

// ---------------------------------------------------------------- activities

export function useActivities<R = Activity[]>(projectId: string, opts: Select<Activity[], R> = {}) {
  return useQuery({
    queryKey: qk.activities.byProject(projectId),
    queryFn: () => frameworkApi.activities(projectId),
    ...opts,
  });
}

export function useActivitySummary<R = ActivitySummary>(projectId: string, opts: Select<ActivitySummary, R> = {}) {
  return useQuery({
    queryKey: qk.activities.summary(projectId),
    queryFn: () => frameworkApi.activitySummary(projectId),
    ...opts,
  });
}

/** Summaries for a page of projects, keyed by project id. */
export function useActivitySummaries(projectIds: string[]) {
  return useQuery({
    queryKey: qk.activities.summaries(projectIds),
    queryFn: () => frameworkApi.activitySummaries(projectIds),
    enabled: projectIds.length > 0,
    placeholderData: keepPreviousData,
  });
}

export function useSaveActivity(projectId: string) {
  return useApiMutation({
    mutationFn: ({ id, body }: { id?: string; body: ActivityRequest }) =>
      id ? frameworkApi.updateActivity(id, body) : frameworkApi.createActivity(projectId, body),
    // lists, the project's summary and the projects list's progress bars
    invalidate: [qk.activities.all],
    success: (a: Activity, { id }) => `Activity "${a.name}" ${id ? "updated" : "added"}`,
    silentError: true,
  });
}

export function useDeleteActivity() {
  return useApiMutation({
    mutationFn: (activity: Activity) => frameworkApi.deleteActivity(activity.id),
    invalidate: [qk.activities.all],
    success: (_, a) => `Activity "${a.name}" deleted`,
  });
}

// ---------------------------------------------------------------- users

/** The users a project manager or activity staff can be picked from. */
export function useUserOptions<R = MinimalUser[]>(opts: Select<MinimalUser[], R> = {}) {
  return useQuery({ queryKey: qk.users.options(), queryFn: frameworkApi.userOptions, staleTime: 60_000, ...opts });
}
