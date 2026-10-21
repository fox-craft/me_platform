"use client";

import { ProgressBar, money, pct } from "./shared";
import { SummaryCards, type SummaryCard } from "./SummaryCards";
import { useActivitySummary } from "@/lib/framework/queries";

/**
 * Headline figures for a project from its activities: budget-weighted progress, and
 * spend against the expense that progress justifies (earned value = Σ budget × % done).
 */
export function ProjectProgressSummary({ projectId, currency }: { projectId: string; currency?: string | null }) {
  const summary = useActivitySummary(projectId);
  const s = summary.data;

  const cards: SummaryCard[] = s
    ? [
        {
          label: "Progress",
          value: <ProgressBar value={s.progress} width="100%" />,
          hint: s.budget
            ? "Budget-weighted progress of the activities."
            : "Average progress of the activities (none has a budget yet).",
        },
        {
          label: "Activities",
          value: `${s.completed} / ${s.activities} completed`,
          hint: "Cancelled activities are not counted.",
        },
        { label: "Budget", value: money(s.budget, currency), hint: "Initial budget of all activities." },
        {
          label: "Justified by progress",
          value: money(s.earnedValue, currency),
          hint: "Σ budget × % done: the expense the progress so far accounts for.",
        },
        {
          label: "Spent",
          value: `${money(s.spent, currency)}${s.budgetUsed != null ? ` (${pct(s.budgetUsed)})` : ""}`,
          hint: "Actual expenses, and the share of the budget used.",
        },
        {
          label: s.costVariance < 0 ? "Spending ahead of progress" : "Under spend",
          value: money(Math.abs(s.costVariance), currency),
          hint: "Justified expense − actual spend.",
          tone: s.costVariance < 0 ? "warning" : "success",
        },
      ]
    : [];

  return <SummaryCards cards={cards} loading={summary.isLoading} />;
}
