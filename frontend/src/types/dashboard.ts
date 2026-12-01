// Dashboard types, mirroring backend/.../corev2/dto (trends, program summaries).

import type { AdminAreas, AggregationMethod, MinimalUser, ProjectStatus } from "./framework";

export type KpiStatus = "ON_TRACK" | "AT_RISK" | "OFF_TRACK" | "NO_TARGET";

/** One value per year, as the trend charts and sparklines draw it. */
export interface YearValue {
  year: number;
  value: number;
}
export type TrendGranularity = "YEARS" | "QUARTERS";
export type Quarter = "Q1" | "Q2" | "Q3" | "Q4";

/** Label the StatusChip understands. */
export const KPI_STATUS_LABELS: Record<KpiStatus, string> = {
  ON_TRACK: "On track",
  AT_RISK: "At risk",
  OFF_TRACK: "Off track",
  NO_TARGET: "No target",
};

/** UNVERIFIED = new (from the pipeline), VERIFIED = approved for the dashboards, FLAGGED = in doubt. */
export type OutcomeStatus = "UNVERIFIED" | "VERIFIED" | "FLAGGED";

/**
 * The outcome filters shared by /v2/outcomes and the /v2/dashboard endpoints (backend
 * OutcomeFilter). Every list takes several values: an outcome matches when, for each field
 * given, it has one of its values.
 */
export interface OutcomeFilter {
  kpiId?: string[];
  kpiCode?: string[];
  programId?: string[];
  projectId?: string[];
  year?: number[];
  quarter?: Quarter[];
  /** 1–12 */
  month?: number[];
  /** country */
  admin0En?: string[];
  region?: string[];
  admin1En?: string[];
  /** "key:value" pairs, e.g. "sex:female"; none means total rows */
  disaggregate?: string[];
  status?: OutcomeStatus[];
  onTrack?: boolean;
  datasetId?: string[];
}

/** What the visible outcomes can be filtered by (backend FilterOptionsResponse). */
export interface FilterOptions {
  years: number[];
  areas: { admin0En: string | null; region: string | null; admin1En: string | null }[];
  /** values per disaggregate key, e.g. sex → [female, male] */
  disaggregates: Record<string, string[]>;
}

export interface TrendPoint {
  year: number;
  /** null at YEARS granularity */
  quarter: Quarter | null;
  value: number | null;
  target: number | null;
  progress: number | null;
  variance: number | null;
  onTrack: boolean | null;
  status: KpiStatus;
  /** 0 for a period with a target but no outcomes yet */
  outcomeCount: number;
}

export interface KpiTrend {
  kpiId: string;
  kpiCode: string;
  kpiName: string;
  unit?: string | null;
  aggregationMethod: AggregationMethod;
  granularity: TrendGranularity;
  baseline: number | null;
  points: TrendPoint[];
}

/** How a set of programs or projects stands on a KPI. */
export interface StatusCounts {
  onTrack: number;
  atRisk: number;
  offTrack: number;
  noTarget: number;
}

/** A KPI at one level: the institution, a program or a project (backend KpiDetailResponse.Performance). */
export interface LevelPerformance {
  /** the program or project; null for the institution */
  id: string | null;
  code: string | null;
  name: string | null;
  /** for a project: the program it reports the KPI under */
  programId: string | null;
  programCode: string | null;
  /** the latest year with data, which the headline figures are for */
  year: number | null;
  value: number | null;
  target: number | null;
  baseline: number | null;
  progress: number | null;
  variance: number | null;
  status: KpiStatus;
  outcomeCount: number;
  points: TrendPoint[];
}

/** One KPI across the levels it is reported at (backend KpiDetailResponse). */
export interface KpiDetail {
  kpiId: string;
  kpiCode: string;
  kpiName: string;
  details?: string | null;
  category?: string | null;
  unit?: string | null;
  aggregationMethod: AggregationMethod;
  institution: LevelPerformance;
  programCount: number;
  projectCount: number;
  programStatus: StatusCounts;
  projectStatus: StatusCounts;
  programs: LevelPerformance[];
  /** one per project and program it reports the KPI under */
  projects: LevelPerformance[];
}

/** A KPI's yearly values along one disaggregate (backend KpiBreakdownResponse). */
export interface KpiBreakdown {
  /** the disaggregate, e.g. "sex" */
  key: string;
  segments: { value: string; years: Record<string, number> }[];
}

export interface ProjectSummary {
  projectId: string;
  code: string;
  name: string;
  summary?: string | null;
  currency?: string | null;
  programId?: string | null;
  /** programs the project reports KPIs under */
  programIds: string[];
  kpiIds: string[];
  firstYear: number | null;
  lastYear: number | null;
  onTrack: number;
  atRisk: number;
  offTrack: number;
  noTarget: number;
  outcomeCount: number;
  /** worst status among the project's KPIs with a target */
  status: KpiStatus;
  startYear?: number | null;
  endYear?: number | null;
  /** the total project budget, in `currency` */
  budget?: number | null;
  /** where the project is in its life; null when not set */
  projectStatus?: ProjectStatus | null;
  manager?: MinimalUser | null;
  areas?: AdminAreas | null;
}

/** A raw Kobo data dump (backend DataLogSummaryResponse). */
export interface DataLogSummary {
  id: string;
  projectId?: string | null;
  projectCode?: string | null;
  programId?: string | null;
  programCode?: string | null;
  assetUid: string;
  submissionCount?: number | null;
  createdDate?: string | null;
}

export interface ProgramSummary {
  programId: string;
  code: string;
  name: string;
  summary?: string | null;
  projects: number;
  projectIds: string[];
  kpis: number;
  firstYear: number | null;
  lastYear: number | null;
  onTrack: number;
  atRisk: number;
  offTrack: number;
  noTarget: number;
  outcomeCount: number;
  /** earliest start / latest end year of its projects */
  startYear?: number | null;
  endYear?: number | null;
  /** its projects' total budgets per currency ("" = no currency); never added across currencies */
  budgets: Record<string, number>;
  /** where its projects work */
  areas?: AdminAreas | null;
}

/** A reference to a KPI, program or project (backend MinimalRef). */
export interface OutcomeRef {
  id: string;
  code: string;
  name: string;
}

/** One raw outcome row of GET /v2/outcomes (backend KpiOutcomeResponse). */
export interface KpiOutcomeRow {
  id: string;
  kpi: OutcomeRef;
  program: OutcomeRef | null;
  project: OutcomeRef | null;
  period: { year: number; quarter: Quarter | null; month: number | null };
  admin: { admin0En: string | null; region: string | null; admin1En: string | null } | null;
  disaggregate: Record<string, string>;
  value: number;
  trend: { progress: number | null; variance: number | null } | null;
  onTrack: boolean | null;
  datasetId: string | null;
  status: OutcomeStatus;
  verifiedBy: string | null;
  verifiedDate: string | null;
  flaggedBy: string | null;
  flaggedDate: string | null;
  /** On a reviewed outcome: what the data now gives, when that differs from the value. */
  pendingValue?: number | null;
}
