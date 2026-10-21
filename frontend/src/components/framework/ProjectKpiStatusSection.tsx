"use client";

import NextLink from "next/link";
import { Button, Stack } from "@mui/material";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import { KpiStatusSection } from "./KpiStatusSection";
import { useKpiTrends, useProjectSummaries } from "@/lib/dashboard/queries";
import { useProgramOptions } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";

/**
 * Where each of the project's KPIs stands (latest year with data, from the project's own
 * outcomes), with a link to its dashboard under each program it reports to.
 */
export function ProjectKpiStatusSection({ projectId }: { projectId: string }) {
  const { has } = usePermissions();
  const summary = useProjectSummaries({ projectId }, { select: (list) => list[0] ?? null });
  const programCodes = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((p) => [p.id, p.code])) as Record<string, string>,
  });
  const trends = useKpiTrends(summary.data?.kpiIds ?? [], { projectId: [projectId] }, "YEARS");
  const s = summary.data;

  return (
    <KpiStatusSection
      subheader="Where each indicator stands in its latest year with data, from this project's outcomes."
      trends={s ? trends.data : []}
      loading={summary.isLoading || trends.isLoading}
      fetching={summary.isFetching || trends.isFetching}
      error={trends.error}
      emptyText="This project doesn't report any KPIs yet."
      actions={
        s &&
        s.programIds.length > 0 &&
        has("dashboard:program-kpis:view") && (
          <Stack direction="row" spacing={1}>
            {s.programIds.map((id) => (
              <Button
                key={id}
                size="small"
                startIcon={<InsightsRoundedIcon />}
                component={NextLink}
                href={`/dashboard/programs/${id}/${projectId}`}
              >
                {s.programIds.length > 1 ? `${programCodes.data?.[id] ?? ""} dashboard` : "View dashboard"}
              </Button>
            ))}
          </Stack>
        )
      }
    />
  );
}
