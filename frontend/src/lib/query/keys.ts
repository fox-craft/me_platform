/**
 * Query keys, hierarchical so a mutation can invalidate a whole branch:
 * invalidating `qk.projects.all` refetches every project list and detail.
 */
export const qk = {
  kpis: {
    all: ["kpis"] as const,
    list: (params: object) => ["kpis", "list", params] as const,
    options: () => ["kpis", "options"] as const,
  },
  programs: {
    all: ["programs"] as const,
    list: (params: object) => ["programs", "list", params] as const,
    options: () => ["programs", "options"] as const,
    detail: (id: string) => ["programs", "detail", id] as const,
  },
  programKpis: {
    all: ["program-kpis"] as const,
    byProgram: (programId: string) => ["program-kpis", programId] as const,
  },
  projects: {
    all: ["projects"] as const,
    list: (params: object) => ["projects", "list", params] as const,
    options: () => ["projects", "options"] as const,
    detail: (id: string) => ["projects", "detail", id] as const,
  },
  projectKpis: {
    all: ["project-kpis"] as const,
    byProject: (projectId: string) => ["project-kpis", projectId] as const,
  },
  activities: {
    all: ["activities"] as const,
    byProject: (projectId: string) => ["activities", "list", projectId] as const,
    summary: (projectId: string) => ["activities", "summary", projectId] as const,
    summaries: (projectIds: string[]) => ["activities", "summaries", projectIds] as const,
  },
  dashboard: {
    all: ["dashboard"] as const,
    trends: (kpiIds: string[], filter: object, granularity: string) =>
      ["dashboard", "trends", kpiIds, filter, granularity] as const,
    programSummaries: (year: number | null) => ["dashboard", "program-summaries", year] as const,
    projectSummaries: (params: object) => ["dashboard", "project-summaries", params] as const,
    dataLogs: (projectId: string) => ["dashboard", "data-logs", projectId] as const,
  },
  gis: {
    all: ["gis"] as const,
    /** Data-log GeoJSON by its filter query string ("" = unfiltered). */
    dataLogs: (query: string) => ["gis", "data-logs", query] as const,
  },
  iam: {
    users: {
      all: ["iam", "users"] as const,
      list: (params: object) => ["iam", "users", "list", params] as const,
      access: (id: string) => ["iam", "users", "access", id] as const,
      invitations: (ids: string[]) => ["iam", "users", "invitations", ids] as const,
      requestCount: () => ["iam", "users", "request-count"] as const,
    },
    roles: ["iam", "roles"] as const,
    permissions: ["iam", "permissions"] as const,
    entities: ["iam", "entities"] as const,
  },
};
