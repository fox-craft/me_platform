import type { Kpi } from "@/types/framework";

/**
 * The distinct KPI categories already in use, for suggesting them when a KPI is created or edited.
 * Taken from KPIs the client has fetched (no extra call): trimmed, case-insensitively unique (the first
 * spelling wins) and sorted.
 */
export function uniqueCategories(kpis: readonly Pick<Kpi, "category">[]): string[] {
  const seen = new Map<string, string>();
  for (const { category } of kpis) {
    const name = category?.trim();
    if (name && !seen.has(name.toLowerCase())) seen.set(name.toLowerCase(), name);
  }
  return [...seen.values()].sort((a, b) => a.localeCompare(b));
}
