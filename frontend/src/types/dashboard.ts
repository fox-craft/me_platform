// Dashboard types, mirroring backend/.../corev2/dto (trends, program summaries).

import type { AggregationMethod } from "./framework";

export type KpiStatus = "ON_TRACK" | "AT_RISK" | "OFF_TRACK" | "NO_TARGET";
export type TrendGranularity = "YEARS" | "QUARTERS";
export type Quarter = "Q1" | "Q2" | "Q3" | "Q4";

/** Label the StatusChip understands. */
export const KPI_STATUS_LABELS: Record<KpiStatus, string> = {
  ON_TRACK: "On track",
  AT_RISK: "At risk",
  OFF_TRACK: "Off track",
  NO_TARGET: "No target",
};

/** The outcome filters shared by /v2/outcomes, /v2/dashboard/metrics and /v2/dashboard/trends. */
export interface OutcomeFilter {
  kpiId?: string;
  kpiCode?: string;
  programId?: string;
  projectId?: string;
  year?: number;
  quarter?: Quarter;
  month?: number;
  admin0En?: string;
  region?: string;
  admin1En?: string;
  /** "key:value" pairs, e.g. "sex:female"; none means total rows */
  disaggregate?: string[];
  status?: "UNVERIFIED" | "VERIFIED";
  onTrack?: boolean;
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
}
