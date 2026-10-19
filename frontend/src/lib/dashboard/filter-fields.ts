"use client";

import * as React from "react";
import { useFilterOptions, useProjectSummaries } from "./queries";
import { scopeFilter, type FilterScope, type ListFilterKey } from "./filters";
import { useKpiOptions, useProgramOptions, useProjectOptions } from "@/lib/framework/queries";

export interface FilterOption {
  value: string | number;
  label: string;
  /** heading the option is listed under */
  group?: string;
}

/** One multi-select filter: its label, its place in the drawer and its choices. */
export interface FilterField {
  key: ListFilterKey;
  /** singular, for the chips: "Country: Nigeria" */
  label: string;
  /** plural, for the selector: "Countries" */
  plural: string;
  section: "Period" | "Scope" | "Location" | "Breakdown" | "Data quality";
  options: FilterOption[];
  loading?: boolean;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "age_group" → "Age group". */
export const humanise = (text: string) => {
  const words = text.replace(/[_-]+/g, " ").trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
};

/** An option's label for a picked value, also when the option is no longer listed. */
export function optionLabel(field: FilterField, value: string | number): string {
  const found = field.options.find((o) => o.value === value);
  if (found) return found.label;
  if (field.key === "disaggregate") {
    const [key, ...rest] = String(value).split(":");
    return `${humanise(key)}: ${humanise(rest.join(":"))}`;
  }
  return String(value);
}

/**
 * The filters offered at a level, with their choices: periods, areas and disaggregates come from
 * the outcomes visible at that level, programs/projects/KPIs from the framework. A program page
 * offers no program filter (it is the program), a project page neither program nor project.
 */
export function useFilterFields(
  scope: FilterScope,
  /** the KPIs of the page, to list only those; all KPIs when omitted */
  kpiIds?: string[],
): FilterField[] {
  const options = useFilterOptions(scopeFilter(scope));
  const programs = useProgramOptions({ enabled: !scope.programId && !scope.projectId });
  const allProjects = useProjectOptions({ enabled: !scope.programId && !scope.projectId });
  const programProjects = useProjectSummaries(
    { programId: scope.programId },
    { enabled: !!scope.programId && !scope.projectId },
  );
  const kpis = useKpiOptions();

  return React.useMemo(() => {
    const projects = scope.programId
      ? (programProjects.data ?? []).map((p) => ({ id: p.projectId, code: p.code, name: p.name }))
      : (allProjects.data ?? []);

    const fields: FilterField[] = [
      {
        key: "year",
        label: "Year",
        plural: "Years",
        section: "Period",
        options: (options.data?.years ?? []).map((y) => ({ value: y, label: String(y) })),
        loading: options.isLoading,
      },
      {
        key: "quarter",
        label: "Quarter",
        plural: "Quarters",
        section: "Period",
        options: ["Q1", "Q2", "Q3", "Q4"].map((q) => ({ value: q, label: q })),
      },
      {
        key: "month",
        label: "Month",
        plural: "Months",
        section: "Period",
        options: MONTHS.map((m, i) => ({ value: i + 1, label: m })),
      },
      {
        key: "programId",
        label: "Program",
        plural: "Programs",
        section: "Scope",
        options: (programs.data ?? []).map((p) => ({ value: p.id, label: `${p.code} · ${p.name}` })),
        loading: programs.isLoading,
      },
      {
        key: "projectId",
        label: "Project",
        plural: "Projects",
        section: "Scope",
        options: projects.map((p) => ({ value: p.id, label: `${p.code} · ${p.name}` })),
        loading: scope.programId ? programProjects.isLoading : allProjects.isLoading,
      },
      {
        key: "kpiId",
        label: "KPI",
        plural: "KPIs",
        section: "Scope",
        options: (kpis.data ?? [])
          .filter((k) => !kpiIds || kpiIds.includes(k.id))
          .map((k) => ({ value: k.id, label: `${k.code} · ${k.name}` })),
        loading: kpis.isLoading,
      },
      // the location selectors (AdminAreaSelect) bring their own cascading choices
      { key: "region", label: "Region", plural: "Regions", section: "Location", options: [] },
      { key: "admin0En", label: "Country", plural: "Countries", section: "Location", options: [] },
      { key: "admin1En", label: "Area", plural: "Sub-national areas", section: "Location", options: [] },
      {
        key: "disaggregate",
        label: "Disaggregate",
        plural: "Disaggregates",
        section: "Breakdown",
        options: Object.entries(options.data?.disaggregates ?? {}).flatMap(([key, values]) =>
          values.map((v) => ({ value: `${key}:${v}`, label: `${humanise(key)}: ${humanise(v)}`, group: humanise(key) })),
        ),
        loading: options.isLoading,
      },
      {
        key: "status",
        label: "Status",
        plural: "Verification status",
        section: "Data quality",
        options: [
          { value: "VERIFIED", label: "Approved" },
          { value: "UNVERIFIED", label: "New" },
          { value: "FLAGGED", label: "Flagged" },
        ],
      },
    ];
    return fields.filter(
      (f) =>
        !(f.key === "programId" && (scope.programId || scope.projectId)) && !(f.key === "projectId" && scope.projectId),
    );
  }, [
    options.data,
    options.isLoading,
    programs.data,
    programs.isLoading,
    allProjects.data,
    allProjects.isLoading,
    programProjects.data,
    programProjects.isLoading,
    kpis.data,
    kpis.isLoading,
    kpiIds,
    scope.programId,
    scope.projectId,
  ]);
}
