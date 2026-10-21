"use client";

import NextLink from "next/link";
import { Button } from "@mui/material";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import { KpiStatusSection } from "./KpiStatusSection";
import { useKpiTrends } from "@/lib/dashboard/queries";
import { useProgramKpis } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";

/** Where each KPI of the program stands (latest year with data, from the program's own outcomes). */
export function ProgramKpiStatusSection({ programId }: { programId: string }) {
  const { has } = usePermissions();
  const links = useProgramKpis(programId, { select: (all) => all.map((l) => l.kpi.id) });
  const trends = useKpiTrends(links.data ?? [], { programId: [programId] }, "YEARS");

  return (
    <KpiStatusSection
      subheader="Where each KPI stands in its latest year with data, from this program's own outcomes."
      trends={links.data?.length ? trends.data : []}
      loading={links.isLoading || trends.isLoading}
      fetching={links.isFetching || trends.isFetching}
      error={links.error ?? trends.error}
      emptyText="No KPIs are linked to this program yet."
      actions={
        has("dashboard:program-kpis:view") && (
          <Button
            size="small"
            startIcon={<InsightsRoundedIcon />}
            component={NextLink}
            href={`/dashboard/programs/${programId}`}
          >
            View dashboard
          </Button>
        )
      }
    />
  );
}
