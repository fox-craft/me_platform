"use client";

import * as React from "react";
import type { OutcomeFilter, OutcomeStatus, Quarter } from "@/types/dashboard";

/** What the user has picked in the dashboard filters; an empty list means "all". */
export interface DashboardFilters {
  kpiId: string[];
  programId: string[];
  projectId: string[];
  year: number[];
  quarter: Quarter[];
  month: number[];
  admin0En: string[];
  region: string[];
  admin1En: string[];
  disaggregate: string[];
  status: OutcomeStatus[];
  /** null = both */
  onTrack: boolean | null;
}

/** The multi-select filters (everything but the on-track switch). */
export type ListFilterKey = Exclude<keyof DashboardFilters, "onTrack">;

export const NO_FILTERS: DashboardFilters = {
  kpiId: [],
  programId: [],
  projectId: [],
  year: [],
  quarter: [],
  month: [],
  admin0En: [],
  region: [],
  admin1En: [],
  disaggregate: [],
  status: [],
  onTrack: null,
};

/** The page's own level: a program page fixes the program, a project page both. */
export interface FilterScope {
  programId?: string;
  projectId?: string;
}

interface DashboardFiltersValue {
  filters: DashboardFilters;
  /** Changes some of the filters. */
  update: (patch: Partial<DashboardFilters>) => void;
  clear: () => void;
}

const DashboardFiltersContext = React.createContext<DashboardFiltersValue | null>(null);

/** Holds the dashboard filters for the "view" pages, so they carry over when drilling down. */
export function DashboardFiltersProvider({ children }: { children: React.ReactNode }) {
  const [filters, setFilters] = React.useState(NO_FILTERS);
  const value = React.useMemo(
    () => ({
      filters,
      update: (patch: Partial<DashboardFilters>) => setFilters((f) => ({ ...f, ...patch })),
      clear: () => setFilters(NO_FILTERS),
    }),
    [filters],
  );
  return <DashboardFiltersContext.Provider value={value}>{children}</DashboardFiltersContext.Provider>;
}

export function useDashboardFilters() {
  const ctx = React.useContext(DashboardFiltersContext);
  if (!ctx) throw new Error("useDashboardFilters must be used within a DashboardFiltersProvider");
  return ctx;
}

const sorted = <T extends string | number>(values: T[]) =>
  [...values].sort((a, b) => (typeof a === "number" && typeof b === "number" ? a - b : String(a).localeCompare(String(b))));

/**
 * The filters as the API's OutcomeFilter, at the page's level: the scope's program/project take
 * the place of the picked ones. Empty filters are left out and values sorted, so equal
 * selections share a query cache entry.
 */
export function toOutcomeFilter(filters: DashboardFilters, scope: FilterScope = {}): OutcomeFilter {
  const programId = scope.programId ? [scope.programId] : filters.programId;
  const projectId = scope.projectId ? [scope.projectId] : filters.projectId;
  const lists = { ...filters, programId, projectId, onTrack: undefined };
  const result: Record<string, unknown> = {};
  Object.entries(lists).forEach(([key, value]) => {
    if (Array.isArray(value) && value.length > 0) result[key] = sorted(value as (string | number)[]);
  });
  if (filters.onTrack != null) result.onTrack = filters.onTrack;
  return result as OutcomeFilter;
}

/** The scope alone, as the filter for the option lists. */
export function scopeFilter(scope: FilterScope): Pick<OutcomeFilter, "programId" | "projectId"> {
  return {
    ...(scope.programId ? { programId: [scope.programId] } : {}),
    ...(scope.projectId ? { projectId: [scope.projectId] } : {}),
  };
}

/** A dashboard's KPIs narrowed to the picked ones (all of them when none is picked). */
export function wantedKpis(kpiIds: string[], filters: DashboardFilters): string[] {
  return filters.kpiId.length ? kpiIds.filter((id) => filters.kpiId.includes(id)) : kpiIds;
}

/** How many of the filters shown at this level are set; `omit` are filters the page doesn't offer. */
export function activeCount(
  filters: DashboardFilters,
  scope: FilterScope = {},
  omit: readonly (keyof DashboardFilters)[] = [],
): number {
  return (Object.keys(filters) as (keyof DashboardFilters)[]).filter((key) => {
    if (omit.includes(key)) return false;
    if ((key === "programId" && (scope.programId || scope.projectId)) || (key === "projectId" && scope.projectId))
      return false;
    const value = filters[key];
    return Array.isArray(value) ? value.length > 0 : value != null;
  }).length;
}

// ---------------------------------------------------------------- period presets

type Period = Pick<DashboardFilters, "year" | "quarter" | "month">;

export interface PeriodPreset {
  id: string;
  label: string;
  period: Period;
}

const QUARTERS: Quarter[] = ["Q1", "Q2", "Q3", "Q4"];

/**
 * Predefined reporting periods, relative to today. Outcomes are reported per year, quarter or
 * month, so the shortest preset is a quarter.
 */
export function periodPresets(today: Date = new Date()): PeriodPreset[] {
  const year = today.getFullYear();
  const q = Math.floor(today.getMonth() / 3);
  const lastQuarter = q === 0 ? { year: year - 1, q: 3 } : { year, q: q - 1 };
  const of = (years: number[], quarter: Quarter[] = []): Period => ({ year: years, quarter, month: [] });
  return [
    { id: "all", label: "All time", period: of([]) },
    { id: "this-quarter", label: "This quarter", period: of([year], [QUARTERS[q]]) },
    { id: "last-quarter", label: "Last quarter", period: of([lastQuarter.year], [QUARTERS[lastQuarter.q]]) },
    { id: "this-year", label: "This year", period: of([year]) },
    { id: "last-year", label: "Last year", period: of([year - 1]) },
    { id: "last-3-years", label: "Last 3 years", period: of([year - 2, year - 1, year]) },
  ];
}

const same = (a: (string | number)[], b: (string | number)[]) =>
  a.length === b.length && sorted(a).every((v, i) => v === sorted(b)[i]);

/** Whether the filters' period is exactly the preset's. */
export function matchesPreset(filters: DashboardFilters, preset: PeriodPreset): boolean {
  return (
    same(filters.year, preset.period.year) &&
    same(filters.quarter, preset.period.quarter) &&
    same(filters.month, preset.period.month)
  );
}
