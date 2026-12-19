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
  targetsBaselines: {
    all: ["targets-baselines"] as const,
    byIndicator: (projectId: string | null, kpiId: string) =>
      ["targets-baselines", projectId ?? "institution", kpiId] as const,
  },
  forms: {
    all: ["forms"] as const,
    /** The caller's forms per project (the Forms page). */
    mine: () => ["forms", "mine"] as const,
    myForm: (formId: string) => ["forms", "mine", formId] as const,
    byProject: (projectId: string) => ["forms", "project", projectId] as const,
    collectors: (formId: string) => ["forms", "collectors", formId] as const,
    /** FormBuilder forms the caller can edit. */
    editable: () => ["forms", "editable"] as const,
    structure: (assetUid: string) => ["forms", "structure", assetUid] as const,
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
    kpiDetail: (kpiId: string, filter: object) => ["dashboard", "kpi-detail", kpiId, filter] as const,
    breakdowns: (kpiId: string, filter: object) => ["dashboard", "breakdowns", kpiId, filter] as const,
    filterOptions: (scope: object) => ["dashboard", "filter-options", scope] as const,
    programSummaries: (filter: object) => ["dashboard", "program-summaries", filter] as const,
    projectSummaries: (params: object, filter: object) => ["dashboard", "project-summaries", params, filter] as const,
    dataLogs: (projectId: string) => ["dashboard", "data-logs", projectId] as const,
  },
  outcomes: {
    all: ["outcomes"] as const,
    list: (filter: object, page: number, size: number, sort: string) =>
      ["outcomes", "list", filter, page, size, sort] as const,
    detail: (id: string) => ["outcomes", "detail", id] as const,
  },
  dataLogs: {
    all: ["data-logs"] as const,
    list: (page: number, size: number, sort: string) => ["data-logs", "list", page, size, sort] as const,
    /** A dump's submissions, all of them or those behind one outcome. */
    submissions: (id: string, outcomeId: string | null, page: number, size: number) =>
      ["data-logs", "submissions", id, outcomeId, page, size] as const,
  },
  users: {
    /** The users a project manager or activity staff can be picked from. */
    options: () => ["users", "options"] as const,
  },
  geo: {
    /** A country's sub-national areas from GeoNames, by alpha-2 code. */
    admin1: (countryCode: string) => ["geo", "admin1", countryCode] as const,
    /** The admin 2 areas inside an admin 1 area (by GeoNames' code for it). */
    admin2: (countryCode: string, admin1Code: string) => ["geo", "admin2", countryCode, admin1Code] as const,
  },
  gis: {
    all: ["gis"] as const,
    /** Submission GeoJSON by its filter query string ("" = unfiltered). */
    submissions: (query: string) => ["gis", "submissions", query] as const,
    /** The programs of the submissions under a filter, with counts (the map legend). */
    programs: (query: string) => ["gis", "programs", query] as const,
    /** One submission's detail. */
    submission: (datasetId: string, submissionId: string) => ["gis", "submission", datasetId, submissionId] as const,
  },
  profile: {
    me: () => ["profile", "me"] as const,
  },
  iam: {
    users: {
      all: ["iam", "users"] as const,
      list: (params: object) => ["iam", "users", "list", params] as const,
      access: (id: string) => ["iam", "users", "access", id] as const,
      provisioning: (ids: string[]) => ["iam", "users", "provisioning", ids] as const,
      requestCount: () => ["iam", "users", "request-count"] as const,
    },
    roles: ["iam", "roles"] as const,
    permissions: ["iam", "permissions"] as const,
    entities: ["iam", "entities"] as const,
  },
};
