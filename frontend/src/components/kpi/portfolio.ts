import type { AdminAreas } from "@/types/framework";

/** Shared by the programs and projects dashboards: money per currency and coverage roll-ups. */

/** "USD 12.4M": a large amount, short enough for a stat card. */
export function compactMoney(value: number, currency?: string | null): string {
  const amount = new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 }).format(value);
  return currency ? `${currency} ${amount}` : amount;
}

/** Amounts per currency, largest first. Currencies are never added together. */
export function byCurrency(amounts: { currency?: string | null; amount?: number | null }[]): [string, number][] {
  const totals = new Map<string, number>();
  for (const { currency, amount } of amounts) {
    if (amount != null) totals.set(currency ?? "", (totals.get(currency ?? "") ?? 0) + amount);
  }
  return [...totals.entries()].sort((a, b) => b[1] - a[1]);
}

/** A stat card's value and caption for totals per currency: the largest, the others beneath. */
export function moneyStat(totals: [string, number][], none: string): { value: string; caption?: string } {
  if (totals.length === 0) return { value: "—", caption: none };
  const [[currency, amount], ...others] = totals;
  return {
    value: compactMoney(amount, currency),
    caption: others.length ? `plus ${others.map(([c, a]) => compactMoney(a, c)).join(", ")}` : undefined,
  };
}

/** The distinct countries a set of programs or projects covers. */
export function countriesOf(list: { areas?: AdminAreas | null }[]): string[] {
  return [...new Set(list.flatMap((item) => item.areas?.admin0 ?? []))].sort((a, b) => a.localeCompare(b));
}

/** "62% on track", over the KPIs that have a status. */
export function onTrackShare(list: { onTrack: number; atRisk: number; offTrack: number }[]): string | undefined {
  const onTrack = list.reduce((sum, i) => sum + i.onTrack, 0);
  const judged = list.reduce((sum, i) => sum + i.onTrack + i.atRisk + i.offTrack, 0);
  return judged ? `${Math.round((onTrack / judged) * 100)}% on track of ${judged} with a target` : undefined;
}
