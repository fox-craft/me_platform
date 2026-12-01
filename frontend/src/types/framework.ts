// M&E framework (corev2) types, mirroring backend/.../corev2/dto.

import type { IndicatorMapping } from "./mapping";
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
  /** The unit (entity) the KPI's data comes from. */
  sourceEntityId?: string | null;
  sourceEntityName?: string | null;
  /** The institution-level default disaggregations, admin areas and filters; project indicators inherit it. */
  disaggregatorConfig?: DisaggregatorConfig | null;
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
  sourceEntityId?: string | null;
  disaggregatorConfig?: DisaggregatorConfig | null;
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
  /** currency of `budget` */
  currency?: string | null;
  startYear?: number | null;
  endYear?: number | null;
  /** the program's total grant value, in `currency` */
  budget?: number | null;
  status?: ProjectStatus | null;
  manager?: MinimalUser | null;
  areas?: AdminAreas | null;
  audit?: Audit;
}

export interface ProgramRequest {
  code: string;
  name: string;
  summary?: string;
  ownerEntityId?: string | null;
  currency?: string | null;
  startYear?: number | null;
  endYear?: number | null;
  budget?: number | null;
  status?: ProjectStatus | null;
  managerId?: string | null;
  areas?: AdminAreas | null;
}

export interface ProgramKpi {
  id: string;
  program: Ref;
  kpi: Ref;
}

/** A platform user as shown beside a project or activity (backend MinimalUser). */
export interface MinimalUser {
  id: string;
  name: string;
}

/** Where a project or activity takes place; each level can hold several areas (backend AdminAreas). */
export interface AdminAreas {
  /** regions of Africa */
  region?: string[] | null;
  /** countries */
  admin0?: string[] | null;
  admin1?: string[] | null;
  admin2?: string[] | null;
}

export type ProjectStatus = "PLANNED" | "ACTIVE" | "ON_HOLD" | "COMPLETED" | "CANCELLED";

export const PROJECT_STATUS_LABELS: Record<ProjectStatus, string> = {
  PLANNED: "Planned",
  ACTIVE: "Active",
  ON_HOLD: "On hold",
  COMPLETED: "Completed",
  CANCELLED: "Cancelled",
};

export interface Project {
  id: string;
  code: string;
  name: string;
  summary?: string | null;
  currency?: string | null;
  ownerEntityId?: string | null;
  linkedEntityIds: string[];
  /** The programs the project was put in (it is also in those its indicators report under). */
  programIds: string[];
  startYear?: number | null;
  endYear?: number | null;
  /** the total project budget, in `currency` */
  budget?: number | null;
  status?: ProjectStatus | null;
  manager?: MinimalUser | null;
  areas?: AdminAreas | null;
  audit?: Audit;
}

export interface ProjectRequest {
  code: string;
  name: string;
  summary?: string;
  currency?: string | null;
  ownerEntityId?: string | null;
  linkedEntityIds?: string[];
  programIds?: string[];
  startYear?: number | null;
  endYear?: number | null;
  budget?: number | null;
  status?: ProjectStatus | null;
  managerId?: string | null;
  areas?: AdminAreas | null;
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
  /** The indicator's own config; ignored while it inherits the KPI's. */
  disaggregatorConfig?: DisaggregatorConfig | null;
  inheritDisaggregatorConfig: boolean;
  /** The config in force: the KPI's when inherited, else the indicator's own. */
  effectiveDisaggregatorConfig?: DisaggregatorConfig | null;
  /** The mapping rules; when set, the block fields above are not used. */
  mapping?: IndicatorMapping | null;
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
  /** true (the default for new indicators): use the KPI's disaggregator config. */
  inheritDisaggregatorConfig?: boolean;
  mapping?: IndicatorMapping | null;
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
  /** the platform users working on the activity */
  assignedStaff: MinimalUser[];
  areas?: AdminAreas | null;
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
  assignedStaffIds?: string[];
  areas?: AdminAreas | null;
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

export type TargetBaselineType = "TARGET" | "BASELINE";
export type Quarter = "Q1" | "Q2" | "Q3" | "Q4";

export interface TargetBaseline {
  id: string;
  type: TargetBaselineType;
  kpi: Ref;
  program?: Ref | null;
  project?: Ref | null;
  period: { year: number; quarter?: Quarter | null; month?: number | null };
  admin?: { admin0En?: string | null; region?: string | null; admin1En?: string | null } | null;
  disaggregate?: Record<string, string> | null;
  value: number | null;
  datasetId?: string | null;
}

export interface TargetBaselineRequest {
  type: TargetBaselineType;
  kpiId: string;
  programId?: string | null;
  projectId?: string | null;
  period: { year: number; quarter?: Quarter | null; month?: number | null };
  admin?: TargetBaseline["admin"];
  disaggregate?: Record<string, string> | null;
  value: number;
  datasetId?: string | null;
}
