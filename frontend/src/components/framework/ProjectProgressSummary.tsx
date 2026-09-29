"use client";

import { Card, CardContent, Grid, Skeleton, Stack, Tooltip, Typography } from "@mui/material";
import { ProgressBar, money, pct } from "./shared";
import { useActivitySummary } from "@/lib/framework/queries";

/**
 * Headline figures for a project from its activities: budget-weighted progress, and
 * spend against the expense that progress justifies (earned value = Σ budget × % done).
 */
export function ProjectProgressSummary({ projectId, currency }: { projectId: string; currency?: string | null }) {
  const summary = useActivitySummary(projectId);
  const s = summary.data;

  const tiles: { label: string; value: React.ReactNode; hint: string; tone?: "warning" | "success" }[] = s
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

  return (
    <Grid container spacing={2}>
      {(s ? tiles : Array.from({ length: 6 }, () => null)).map((tile, i) => (
        <Grid key={i} size={{ xs: 12, sm: 6, md: 4, lg: 2 }}>
          <Card sx={{ height: "100%" }}>
            <CardContent>
              {tile ? (
                <Tooltip title={tile.hint} placement="top-start">
                  <Stack spacing={0.75}>
                    <Typography variant="caption" color="text.secondary">
                      {tile.label}
                    </Typography>
                    <Typography
                      variant="subtitle1"
                      className="tabular-nums"
                      sx={{
                        fontWeight: 700,
                        color:
                          tile.tone === "warning"
                            ? "warning.main"
                            : tile.tone === "success"
                              ? "success.main"
                              : undefined,
                      }}
                      component="div"
                    >
                      {tile.value}
                    </Typography>
                  </Stack>
                </Tooltip>
              ) : summary.isError ? (
                <Typography variant="caption" color="text.secondary">
                  —
                </Typography>
              ) : (
                <Skeleton height={48} />
              )}
            </CardContent>
          </Card>
        </Grid>
      ))}
    </Grid>
  );
}
