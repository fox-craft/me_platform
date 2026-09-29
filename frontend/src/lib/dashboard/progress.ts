import type { ActivitySummary } from "@/types/framework";

/**
 * A group of projects' activity progress: the plain mean of the projects that have activities
 * (budgets can be in different currencies, so they aren't used as weights). null when none has any.
 */
export function meanProgress(
  projectIds: string[] | undefined,
  summaries: Record<string, ActivitySummary> | undefined,
): { progress: number | null; withActivities: number } {
  const values = (projectIds ?? [])
    .map((id) => summaries?.[id])
    .filter((s): s is ActivitySummary => !!s && s.activities > 0)
    .map((s) => s.progress);
  return {
    progress: values.length ? values.reduce((a, b) => a + b, 0) / values.length : null,
    withActivities: values.length,
  };
}
