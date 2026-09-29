// M&E framework (corev2) types, mirroring backend/.../corev2/dto.

import type { Audit } from "./iam";

export type AggregationMethod =
  "SUM" | "COUNT" | "DISTINCT_COUNT" | "AVERAGE" | "WEIGHTED_AVERAGE" | "PERCENTAGE" | "RATIO" | "LATEST";

export const AGGREGATION_LABELS: Record<AggregationMethod, string> = {
  SUM: "Sum",
  COUNT: "Count",
  DISTINCT_COUNT: "Distinct count",
  AVERAGE: "Average",
  WEIGHTED_AVERAGE: "Weighted average",
  PERCENTAGE: "Percentage",
  RATIO: "Ratio",
  LATEST: "Latest value",
};

/** Count based methods count submissions, so a project indicator using them has no value question. */
export const COUNT_BASED: AggregationMethod[] = ["COUNT", "DISTINCT_COUNT"];

export interface Ref {
  id: string;
  code: string;
  name: string;
}

export interface Kpi {
  id: string;
  code: string;
  name: string;
  details?: string | null;
  category?: string | null;
  unit?: string | null;
  aggregationMethod: AggregationMethod;
  donorRelevant: boolean;
  sensitive: boolean;
  audit?: Audit;
}

export interface KpiRequest {
  code: string;
  name: string;
  details?: string;
  category?: string;
  unit?: string;
  aggregationMethod: AggregationMethod;
  donorRelevant: boolean;
  sensitive: boolean;
}

export interface Program {
  id: string;
  code: string;
  name: string;
  summary?: string | null;
  ownerEntityId?: string | null;
  audit?: Audit;
}

export interface ProgramRequest {
  code: string;
  name: string;
  summary?: string;
  ownerEntityId?: string | null;
}

export interface ProgramKpi {
  id: string;
  program: Ref;
  kpi: Ref;
}

export interface Project {
  id: string;
  code: string;
  name: string;
  summary?: string | null;
  currency?: string | null;
  ownerEntityId?: string | null;
  linkedEntityIds: string[];
  audit?: Audit;
}

export interface ProjectRequest {
  code: string;
  name: string;
  summary?: string;
  currency?: string | null;
  ownerEntityId?: string | null;
  linkedEntityIds?: string[];
}

export interface DisaggregatorConfig {
  disaggregatorMappings?: Record<string, string> | null;
  aggregateMethod?: AggregationMethod | null;
  adminMappings?: Record<string, string> | null;
  filterMappings?: Record<string, string> | null;
}

/** A KPI a project reports, and where its data comes from (a block of the project's Kobo survey). */
export interface ProjectKpi {
  id: string;
  project: Ref;
  program: Ref;
  kpi: Ref;
  localIndicators: string[];
  localOutcomes: string[];
  dataSourceConfig?: Record<string, unknown> | null;
  assetUid?: string | null;
  blockKey?: string | null;
  valueQuestion?: string | null;
  disaggregatorConfig?: DisaggregatorConfig | null;
  audit?: Audit;
}

export interface ProjectKpiRequest {
  projectId: string;
  programId: string;
  kpiId: string;
  localIndicators: string[];
  localOutcomes: string[];
  dataSourceConfig?: Record<string, unknown> | null;
  assetUid?: string | null;
  blockKey?: string | null;
  valueQuestion?: string | null;
  disaggregatorConfig?: DisaggregatorConfig | null;
}

export type ActivityStatus = "PLANNED" | "IN_PROGRESS" | "ON_HOLD" | "COMPLETED" | "CANCELLED";

export const ACTIVITY_STATUS_LABELS: Record<ActivityStatus, string> = {
  PLANNED: "Planned",
  IN_PROGRESS: "In progress",
  ON_HOLD: "On hold",
  COMPLETED: "Completed",
  CANCELLED: "Cancelled",
};

export interface Activity {
  id: string;
  projectId: string;
  code?: string | null;
  name: string;
  description?: string | null;
  lead?: string | null;
  startDate?: string | null;
  endDate?: string | null;
  budget?: number | null;
  spent?: number | null;
  /** % done, 0-100 */
  progress: number;
  status: ActivityStatus;
  /** budget × progress %: the expense the progress justifies */
  earnedValue?: number | null;
  /** earnedValue − spent: negative when spending runs ahead of progress */
  costVariance?: number | null;
  audit?: Audit;
}

export interface ActivityRequest {
  code?: string;
  name: string;
  description?: string;
  lead?: string;
  startDate?: string | null;
  endDate?: string | null;
  budget?: number | null;
  spent?: number | null;
  progress: number;
  status?: ActivityStatus | null;
}

/** A project's progress from its non-cancelled activities. */
export interface ActivitySummary {
  projectId: string;
  activities: number;
  completed: number;
  budget: number;
  spent: number;
  earnedValue: number;
  costVariance: number;
  /** budget-weighted % done */
  progress: number;
  /** spent / budget, % (null without budgets) */
  budgetUsed?: number | null;
}
