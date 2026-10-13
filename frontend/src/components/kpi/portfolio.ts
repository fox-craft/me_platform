import type { AdminAreas } from "@/types/framework";

/** Shared by the programs and projects dashboards: money per currency and coverage roll-ups. */

const symbols = new Map<string, string>();

/** A currency's sign ("USD" → "$", "NGN" → "₦"); the code itself when it has none (or is unknown). */
export function currencySymbol(currency: string): string {
  const code = currency.trim().toUpperCase();
  let symbol = symbols.get(code);
  if (symbol === undefined) {
    try {
      symbol =
        new Intl.NumberFormat("en", { style: "currency", currency: code, currencyDisplay: "narrowSymbol" })
          .formatToParts(0)
          .find((part) => part.type === "currency")?.value ?? code;
    } catch {
      symbol = code; // not a valid ISO code
    }
    symbols.set(code, symbol);
  }
  return symbol;
}

/** A large amount, short enough for a stat card: "12.4M". */
export function compactAmount(value: number): string {
  return new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 }).format(value);
}

/** "$12.4M": the currency's sign before the amount (a bare code gets a space: "CHF 12.4M"). */
export function compactMoney(value: number, currency?: string | null): string {
  const amount = compactAmount(value);
  if (!currency) return amount;
  const symbol = currencySymbol(currency);
  return /^[A-Za-z]+$/.test(symbol) ? `${symbol} ${amount}` : `${symbol}${amount}`;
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
export function moneyStat(
  totals: [string, number][],
  none: string,
): { value: string; unit?: string; caption?: string } {
  if (totals.length === 0) return { value: "—", caption: none };
  const [[currency, amount], ...others] = totals;
  return {
    value: compactAmount(amount),
    unit: currency ? currencySymbol(currency) : undefined,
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
