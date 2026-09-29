import type { KpiTrend, TrendPoint } from "@/types/dashboard";

/** Shared by the institution, program and project dashboards. */

export const isPercentUnit = (unit?: string | null) => !!unit && /^(%|percent|percentage)$/i.test(unit.trim());

export function formatNumber(value: number, unit?: string | null): string {
  if (isPercentUnit(unit)) return `${value.toLocaleString(undefined, { maximumFractionDigits: 1 })}%`;
  return value.toLocaleString(undefined, { maximumFractionDigits: Math.abs(value) < 10 ? 2 : 0 });
}

/** The point shown for a KPI: the selected year's, else its latest year with outcomes. */
export function headline(trend: KpiTrend | undefined, year: number | null): TrendPoint | null {
  if (!trend) return null;
  if (year != null) return trend.points.find((p) => p.year === year) ?? null;
  const withData = trend.points.filter((p) => p.outcomeCount > 0);
  return withData.length ? withData[withData.length - 1] : null;
}

/** The yearly values with outcomes, as the Sparkline/KpiTrendChart series. */
export function series(trend: KpiTrend | undefined): { year: number; value: number }[] {
  return (trend?.points ?? [])
    .filter((p) => p.value != null && p.outcomeCount > 0)
    .map((p) => ({ year: p.year, value: p.value as number }));
}

/** Years with outcomes across the trends, newest first. */
export function yearsWithData(trends: Iterable<KpiTrend> | undefined): number[] {
  const all = new Set<number>();
  for (const t of trends ?? []) t.points.forEach((p) => p.outcomeCount > 0 && all.add(p.year));
  return [...all].sort((a, b) => b - a);
}

/** select: trends keyed by KPI id. */
export const byKpiId = (trends: KpiTrend[]) => new Map(trends.map((t) => [t.kpiId, t]));

/** "2023–2025", "2025" or null. */
export function yearsLabel(first?: number | null, last?: number | null): string | null {
  if (!first) return null;
  return first === last || !last ? String(first) : `${first}–${last}`;
}
