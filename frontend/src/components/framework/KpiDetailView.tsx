"use client";

import * as React from "react";
import NextLink from "next/link";
import { Alert, Box, Button, Paper, Skeleton, Stack, Typography } from "@mui/material";
import CompareArrowsRoundedIcon from "@mui/icons-material/CompareArrowsRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { formatNumber, isPercentUnit } from "@/components/kpi/kpi-format";
import { KpiDetails } from "./KpiDetails";
import { IndicatorTargets } from "./IndicatorTargets";
import { KpiFormDialog } from "./KpiFormDialog";
import { KpiProgramsProgress, KpiProjectsProgress } from "./KpiLevelProgress";
import { SummaryCards, type SummaryCard } from "./SummaryCards";
import { useKpiDetail } from "@/lib/dashboard/queries";
import { useKpiOptions } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";
import type { KpiDetail, StatusCounts } from "@/types/dashboard";
import type { Kpi } from "@/types/framework";

const standing = (c: StatusCounts) => `${c.onTrack} on track · ${c.atRisk} at risk · ${c.offTrack} off track`;

function summaryCards(d: KpiDetail): SummaryCard[] {
  const i = d.institution;
  return [
    {
      label: "Institution",
      value: i.value != null ? formatNumber(i.value, d.unit) : "—",
      caption: i.year != null ? `${isPercentUnit(d.unit) ? "" : `${d.unit ?? ""} · `}${i.year}` : "no data yet",
    },
    {
      label: "Target",
      value: i.target != null ? formatNumber(i.target, d.unit) : "—",
      caption: i.progress != null ? `${i.progress.toFixed(0)}% of the way from baseline` : "no target for that year",
    },
    { label: "Programs reporting", value: d.programCount, caption: standing(d.programStatus) },
    { label: "Projects reporting", value: d.projectCount, caption: standing(d.projectStatus) },
    { label: "Outcome records", value: i.outcomeCount.toLocaleString(), caption: "at institution level, all years" },
  ];
}

/**
 * One KPI of the framework: header, details, headline figures, then the programs and projects
 * reporting it, each with its own figures and status.
 */
export function KpiDetailView({ kpiId }: { kpiId: string }) {
  const { has } = usePermissions();
  const detail = useKpiDetail(kpiId);
  // the registry entry, for editing
  const kpi = useKpiOptions<Kpi | undefined>({ select: (all) => all.find((k) => k.id === kpiId) });
  const [editing, setEditing] = React.useState(false);
  const d = detail.data;

  return (
    <Stack spacing={3}>
      <Box>
        <PageHeader
          title={d?.kpiName ?? kpi.data?.name ?? "…"}
          description={d?.details}
          action={
            <Stack direction="row" spacing={1}>
              {has("dashboard:compare:view") && (
                <Button
                  variant="outlined"
                  startIcon={<CompareArrowsRoundedIcon />}
                  component={NextLink}
                  href={`/dashboard/compare?kpiId=${kpiId}`}
                >
                  Compare
                </Button>
              )}
              {kpi.data && has("kpis:edit") && (
                <Button variant="outlined" startIcon={<EditRoundedIcon />} onClick={() => setEditing(true)}>
                  Edit KPI
                </Button>
              )}
            </Stack>
          }
        />
        {d && <KpiDetails detail={d} kpi={kpi.data} />}
      </Box>

      {detail.error && <Alert severity="error">Could not load this KPI: {detail.error.message}</Alert>}
      {detail.isLoading && <Skeleton variant="rounded" height={96} />}

      {d && (
        <>
          <SummaryCards cards={summaryCards(d)} count={5} />
          <KpiProgramsProgress rows={d.programs} unit={d.unit} />
          <KpiProjectsProgress rows={d.projects} unit={d.unit} />
        </>
      )}

      {has("targets:view") && (
        <Paper variant="outlined" sx={{ p: 2 }}>
          <Stack spacing={1}>
            <Typography variant="h6">Institution targets</Typography>
            <Typography variant="body2" color="text.secondary">
              Targets and baselines for this KPI across the institution, independent of any program or project.
            </Typography>
            <IndicatorTargets kpiId={kpiId} />
          </Stack>
        </Paper>
      )}

      {editing && kpi.data && <KpiFormDialog kpi={kpi.data} onClose={() => setEditing(false)} />}
    </Stack>
  );
}
