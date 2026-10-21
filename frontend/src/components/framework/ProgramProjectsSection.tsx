"use client";

import NextLink from "next/link";
import {
  Alert,
  Card,
  CardHeader,
  LinearProgress,
  Link,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { StatusChip } from "@/components/common/StatusChip";
import { KpiStatusDots } from "@/components/kpi/KpiStatusDots";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { ProgressBar, money, pct } from "./shared";
import { StatusSummary } from "./StatusSummary";
import { useProjectSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries } from "@/lib/framework/queries";
import { KPI_STATUS_LABELS } from "@/types/dashboard";

/** The projects reporting under a program: their KPI standing, activity progress, budget use and overall status. */
export function ProgramProjectsSection({ programId }: { programId: string }) {
  const projects = useProjectSummaries({ programId });
  const projectIds = (projects.data ?? []).map((p) => p.projectId);
  const activities = useActivitySummaries(projectIds);

  return (
    <Card>
      <CardHeader
        title="Projects"
        subheader="The projects reporting under this program, each judged on its own KPIs."
        slotProps={{ title: { variant: "h6" } }}
        action={<StatusSummary statuses={(projects.data ?? []).map((p) => p.status)} />}
      />
      {(projects.isFetching || activities.isFetching) && <LinearProgress />}
      {projects.error && (
        <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
          {projects.error.message}
        </Alert>
      )}
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Project</TableCell>
              <TableCell>KPIs</TableCell>
              <TableCell sx={{ width: 180 }}>Progress</TableCell>
              <TableCell align="right">Budget used</TableCell>
              <TableCell>Status</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {(projects.data ?? []).map((project) => {
              const a = activities.data?.[project.projectId];
              return (
                <TableRow key={project.projectId} hover>
                  <TableCell sx={{ maxWidth: 380 }}>
                    <Link
                      component={NextLink}
                      href={`/admin/framework/projects/${project.projectId}`}
                      underline="hover"
                      sx={{ fontWeight: 600 }}
                    >
                      {project.name}
                    </Link>
                    <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                      {project.code} · {yearsLabel(project.firstYear, project.lastYear) ?? "no data yet"}
                    </Typography>
                  </TableCell>
                  <TableCell>
                    <KpiStatusDots onTrack={project.onTrack} atRisk={project.atRisk} offTrack={project.offTrack} />
                  </TableCell>
                  <TableCell>
                    {a?.activities ? (
                      <ProgressBar value={a.progress} />
                    ) : (
                      <Typography variant="caption" color="text.secondary">
                        no activities
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell align="right" className="tabular-nums">
                    {a?.budget ? (
                      <>
                        <Typography variant="body2" component="span">
                          {pct(a.budgetUsed)}
                        </Typography>
                        <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                          {money(a.spent, project.currency)} of {money(a.budget, project.currency)}
                        </Typography>
                      </>
                    ) : (
                      "—"
                    )}
                  </TableCell>
                  <TableCell>
                    <StatusChip status={KPI_STATUS_LABELS[project.status]} />
                  </TableCell>
                </TableRow>
              );
            })}
            {projects.data?.length === 0 && (
              <TableRow>
                <TableCell colSpan={5}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                    No projects report under this program yet.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
    </Card>
  );
}
