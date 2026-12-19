// An indicator's mapping document (ProjectKpi.mapping), as the pipeline reads it
// (kobo_pipeline/mapping.py) and the API validates it (corev2/mapping/MappingValidator).

export type MeasureType =
  | "count"
  | "distinct_count"
  | "sum"
  | "average"
  | "weighted_average"
  | "percentage"
  | "ratio"
  | "latest";

export type DistinctScope = "submission" | "quarter" | "year" | "project";
export type IdentityCleaner = "text" | "code" | "phone" | "id_or_phone";
export type OnMissingIdentity = "exclude" | "count_each" | "fail";
export type PeriodGrain = "year" | "quarter" | "month";

export type FilterOperator =
  | "eq"
  | "ne"
  | "in"
  | "contains"
  | "gt"
  | "gte"
  | "lt"
  | "lte"
  | "between"
  | "blank"
  | "filled";

export interface FieldCondition {
  field: string;
  op: FilterOperator;
  value?: string | string[] | number | number[] | null;
}

/** A condition on any entry of a repeat, or a nested group. */
export type FilterCondition = FieldCondition | { repeat: string; where: FilterGroup } | FilterGroup;
export type FilterGroup = { all: FilterCondition[] } | { any: FilterCondition[] };

export interface IdentityKey {
  fields: { field: string; clean: IdentityCleaner }[];
}

export interface MappingDimension {
  name: string;
  field?: string;
  /** The first filled of these answers. */
  fields?: string[];
  type: "person" | "record";
  values?: Record<string, string>;
  bands?: { min: number; max: number; label: string }[];
  missing: "unknown" | "omit";
  multiple?: "single" | "split";
}

export interface IndicatorMapping {
  schemaVersion: 2;
  unit: { level: "submission" } | { level: "repeat"; path: string };
  filters?: FilterGroup | null;
  measure: {
    type: MeasureType;
    field?: string;
    weightField?: string;
    denominatorField?: string;
    positiveValues?: string[];
    excludeValues?: string[];
    scope?: DistinctScope;
    identity?: IdentityKey[];
    onMissing?: OnMissingIdentity;
  };
  period?: { date?: string; grain?: PeriodGrain };
  geography?: {
    country?: string;
    admin1?: string;
    region?: string;
    /** Names for the codes a select question stores, per level (from the form's choices). */
    labels?: Partial<Record<"country" | "admin1" | "region", Record<string, string>>>;
    /** The country when the form has no country question. */
    defaultCountry?: string;
  };
  dimensions?: MappingDimension[];
  combinations?: string[][];
}

export const MEASURE_LABELS: Record<MeasureType, string> = {
  count: "Count",
  distinct_count: "Distinct count",
  sum: "Sum",
  average: "Average",
  weighted_average: "Weighted average",
  percentage: "Percentage",
  ratio: "Ratio",
  latest: "Latest value",
};

export const SCOPE_LABELS: Record<DistinctScope, string> = {
  submission: "Each submission",
  quarter: "Each quarter",
  year: "Each year",
  project: "The whole project",
};

export const CLEANER_LABELS: Record<IdentityCleaner, string> = {
  id_or_phone: "ID or phone number",
  phone: "Phone number",
  text: "Name or text",
  code: "Code",
};

export const OPERATOR_LABELS: Record<FilterOperator, string> = {
  eq: "is",
  ne: "is not",
  in: "is one of",
  contains: "includes (multiple choice)",
  gt: "is more than",
  gte: "is at least",
  lt: "is less than",
  lte: "is at most",
  between: "is between",
  blank: "is blank",
  filled: "is filled",
};

export const COMMON_DIMENSIONS = ["sex", "age_band", "age_group", "crop", "topic", "participant_type", "partner_type"];
