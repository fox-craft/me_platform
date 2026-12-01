import type { FormGroup, FormQuestion } from "@/types/forms";
import {
  MEASURE_LABELS,
  SCOPE_LABELS,
  type IndicatorMapping,
  type MeasureType,
} from "@/types/mapping";

/** Measures that read each unit's own answer: at repeat level it must be inside the repeat. */
export const OWN_VALUE_MEASURES: MeasureType[] = ["sum", "average", "weighted_average", "percentage", "ratio"];

export const newMapping = (): IndicatorMapping => ({
  schemaVersion: 2,
  unit: { level: "submission" },
  measure: { type: "count" },
  period: { date: "_submission_time", grain: "quarter" },
  geography: {},
  dimensions: [],
});

export const unitPath = (mapping: IndicatorMapping) =>
  mapping.unit.level === "repeat" ? mapping.unit.path : null;

const inside = (path: string, group: string) => path === group || path.startsWith(`${group}/`);

/** The questions a unit can read: its own and its parents', never those of another repeat. */
export function questionsForUnit(questions: FormQuestion[], groups: FormGroup[], unit: string | null) {
  const repeats = groups.filter((g) => g.repeat).map((g) => g.path);
  return questions.filter((q) =>
    repeats.every((repeat) => !q.path.startsWith(`${repeat}/`) || (unit !== null && inside(unit, repeat))),
  );
}

/** What still has to be filled in before the mapping can be saved (the API checks the rest). */
export function mappingProblems(mapping: IndicatorMapping, kpiMethod?: string): string[] {
  const problems: string[] = [];
  const { measure } = mapping;
  const unit = unitPath(mapping);
  if (mapping.unit.level === "repeat" && !mapping.unit.path) problems.push("Pick the repeat to count.");
  if (measure.type !== "count" && measure.type !== "distinct_count" && !measure.field) {
    problems.push("Pick the value question.");
  }
  if (measure.type === "ratio" && !measure.denominatorField) problems.push("Pick the denominator question.");
  if (measure.type === "weighted_average" && !measure.weightField) problems.push("Pick the weight question.");
  if (unit && OWN_VALUE_MEASURES.includes(measure.type)) {
    const outside = [measure.field, measure.weightField, measure.denominatorField].some(
      (f) => f && f.includes("/") && !f.startsWith(`${unit}/`),
    );
    if (outside) {
      problems.push("The value must be inside the counted repeat; to use a parent value, count whole submissions.");
    }
  }
  if (measure.type === "distinct_count") {
    if (!measure.scope) problems.push("Say what “distinct” covers.");
    if (!measure.identity?.length || measure.identity.some((k) => !k.fields.length || k.fields.some((f) => !f.field))) {
      problems.push("Each identity key needs its question.");
    }
    const grain = mapping.period?.grain ?? "quarter";
    if (kpiMethod === "LATEST" && !((measure.scope === "quarter" || measure.scope === "year") && grain === measure.scope)) {
      problems.push(
        "This KPI shows its latest period only: count per quarter with quarterly periods, or per year with yearly periods.",
      );
    }
  }
  const conditions = mapping.filters ? Object.values(mapping.filters)[0] : [];
  if (conditions.some((c) => "field" in c && !c.field)) problems.push("Each condition needs its question.");
  const names = (mapping.dimensions ?? []).map((d) => d.name);
  if ((mapping.dimensions ?? []).some((d) => !d.name || !(d.field || d.fields?.length))) {
    problems.push("Each disaggregation needs a name and a question.");
  }
  if (names.some((n) => n && !/^[a-z0-9_]+$/.test(n))) {
    problems.push("Disaggregation names use lower case letters, digits and _.");
  }
  if (new Set(names).size !== names.length) problems.push("Disaggregation names must be different.");
  return problems;
}

/** One line saying what an indicator counts, for the indicator table. */
export function describeMapping(mapping: IndicatorMapping): string {
  const unit = mapping.unit.level === "repeat" ? `each ${mapping.unit.path.split("/").pop()} entry` : "submissions";
  const { type, field, scope } = mapping.measure;
  const what = field ? ` of ${field.split("/").pop()}` : "";
  const window = type === "distinct_count" && scope ? `, ${SCOPE_LABELS[scope].toLowerCase()}` : "";
  return `${MEASURE_LABELS[type]}${what} over ${unit}${window}`;
}
