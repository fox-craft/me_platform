"use client";

import * as React from "react";
import NextLink from "next/link";
import { Alert, Box, Button, Stack } from "@mui/material";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { ProgramDetails } from "./ProgramDetails";
import { ProgramFormDialog } from "./ProgramFormDialog";
import { ProgramKpiStatusSection } from "./ProgramKpiStatusSection";
import { ProgramKpisSection } from "./ProgramKpisSection";
import { ProgramProjectsSection } from "./ProgramProjectsSection";
import { ProgressBar, money } from "./shared";
import { SummaryCards, type SummaryCard } from "./SummaryCards";
import { useProgramSummaries, useProjectSummaries } from "@/lib/dashboard/queries";
import { meanProgress } from "@/lib/dashboard/progress";
import { useActivitySummaries, useProgram } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";

/**
 * A program: header, details, headline cards, then where its KPIs stand, its projects and the
 * KPIs it reports (linked here, for its projects to report as indicators).
 */
export function ProgramDetailView({ programId }: { programId: string }) {
  const { has } = usePermissions();
  const program = useProgram(programId);
  // the program's card from the shared (cached) program summaries
  const summary = useProgramSummaries({}, { select: (list) => list.find((p) => p.programId === programId) });
  const projects = useProjectSummaries({ programId });
  const projectIds = (projects.data ?? []).map((p) => p.projectId);
  const activities = useActivitySummaries(projectIds);
  const { progress, withActivities } = meanProgress(projectIds, activities.data);
  const [editing, setEditing] = React.useState(false);
  const p = program.data;
  const s = summary.data;

  const cards: SummaryCard[] = s
    ? [
        {
          label: "Activity progress",
          value: progress != null ? <ProgressBar value={progress} width="100%" /> : "—",
          caption:
            progress != null
              ? `mean of ${withActivities} of ${projectIds.length} projects with activities`
              : "no activities recorded yet",
        },
        { label: "Projects", value: s.projects },
        {
          label: "KPIs",
          value: s.kpis,
          caption: `${s.onTrack} on track · ${s.atRisk} at risk · ${s.offTrack} off track`,
        },
        {
          label: "Grant value",
          value: p?.budget != null ? money(p.budget, p.currency) : "—",
          hint: "The program's total grant value.",
        },
        { label: "Reporting", value: yearsLabel(s.firstYear, s.lastYear) ?? "No data yet" },
        { label: "Outcome records", value: s.outcomeCount.toLocaleString(), caption: "all years" },
      ]
    : [];

  return (
    <Stack spacing={3}>
      {program.error && <Alert severity="error">{program.error.message}</Alert>}
      <Box>
        <PageHeader
          title={p?.name ?? "…"}
          description={p?.summary}
          action={
            <Stack direction="row" spacing={1}>
              {has("dashboard:program-kpis:view") && (
                <Button
                  variant="outlined"
                  startIcon={<InsightsRoundedIcon />}
                  component={NextLink}
                  href={`/dashboard/programs/${programId}`}
                >
                  KPI dashboard
                </Button>
              )}
              {p && has("programs:edit") && (
                <Button variant="outlined" startIcon={<EditRoundedIcon />} onClick={() => setEditing(true)}>
                  Edit program
                </Button>
              )}
            </Stack>
          }
        />
        {p && <ProgramDetails program={p} />}
      </Box>

      <SummaryCards cards={cards} loading={summary.isLoading} />
      <ProgramKpiStatusSection programId={programId} />
      <ProgramProjectsSection programId={programId} />
      <ProgramKpisSection programId={programId} />

      {editing && p && <ProgramFormDialog program={p} onClose={() => setEditing(false)} />}
    </Stack>
  );
}
