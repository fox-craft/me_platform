"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Button,
  Card,
  Grid,
  LinearProgress,
  Link,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { ProgressBar, money, pct } from "./shared";
import { KpiStatusDots } from "@/components/kpi/KpiStatusDots";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { useProgramSummaries, useProjectSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries, useProgram } from "@/lib/framework/queries";
import { meanProgress } from "@/lib/dashboard/progress";
import { KPI_STATUS_LABELS } from "@/types/dashboard";
import { PROJECT_STATUS_LABELS } from "@/types/framework";
import { AdminAreasText } from "@/components/geo/AdminAreasField";

function Stat({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Card sx={{ p: 2.5, height: "100%" }}>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
        {label}
      </Typography>
      {children}
    </Card>
  );
}

/** A program: its KPI status, activity progress across its projects, and the projects themselves. */
export function ProgramDetailView({ programId }: { programId: string }) {
  const program = useProgram(programId);
  // the program's card from the shared (cached) program summaries
  const summary = useProgramSummaries({}, { select: (list) => list.find((p) => p.programId === programId) });
  const projects = useProjectSummaries({ programId });
  const projectIds = (projects.data ?? []).map((p) => p.projectId);
  const activities = useActivitySummaries(projectIds);
  const { progress, withActivities } = meanProgress(projectIds, activities.data);
  const s = summary.data;

  return (
    <>
      <PageHeader
        title={program.data?.name ?? "…"}
        description={program.data ? [program.data.code, program.data.summary].filter(Boolean).join(" · ") : undefined}
        action={
          <Button
            variant="outlined"
            startIcon={<InsightsRoundedIcon />}
            component={NextLink}
            href={`/dashboard/programs/${programId}`}
          >
            KPI dashboard
          </Button>
        }
      />
      {program.data && (
        <Stack direction="row" sx={{ flexWrap: "wrap", columnGap: 3, rowGap: 0.5, mb: 2, mt: -1.5, alignItems: "center" }}>
          {(
            [
              ["Status", program.data.status && PROJECT_STATUS_LABELS[program.data.status]],
              ["Duration", yearsLabel(program.data.startYear ?? program.data.endYear, program.data.endYear)],
              ["Program manager", program.data.manager?.name],
              ["Grant value", program.data.budget != null ? money(program.data.budget, program.data.currency) : null],
            ] as const
          )
            .filter(([, value]) => value)
            .map(([label, value]) => (
              <Typography key={label} variant="body2">
                <Typography component="span" variant="body2" color="text.secondary">
                  {label}:
                </Typography>{" "}
                {value}
              </Typography>
            ))}
          <AdminAreasText areas={program.data.areas} max={8} />
        </Stack>
      )}
      {program.error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {program.error.message}
        </Alert>
      )}

      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, md: 4 }}>
          <Stat label="Activity progress">
            {progress != null ? (
              <>
                <ProgressBar value={progress} width="100%" />
                <Typography variant="caption" color="text.secondary">
                  mean of {withActivities} of {projectIds.length} projects with activities
                </Typography>
              </>
            ) : (
              <Typography variant="body2" color="text.secondary">
                {activities.isLoading || projects.isLoading ? <Skeleton width={120} /> : "No activities recorded yet"}
              </Typography>
            )}
          </Stat>
        </Grid>
        <Grid size={{ xs: 12, md: 4 }}>
          <Stat label={`KPIs (${s?.kpis ?? "…"})`}>
            {s ? (
              <Stack spacing={0.75}>
                <KpiStatusDots onTrack={s.onTrack} atRisk={s.atRisk} offTrack={s.offTrack} />
                <Typography variant="caption" color="text.secondary">
                  latest year with data per KPI · {s.noTarget} without data or target
                </Typography>
              </Stack>
            ) : (
              <Skeleton width={120} />
            )}
          </Stat>
        </Grid>
        <Grid size={{ xs: 12, md: 4 }}>
          <Stat label="Reporting">
            {s ? (
              <>
                <Typography variant="h6" sx={{ fontWeight: 700 }}>
                  {yearsLabel(s.firstYear, s.lastYear) ?? "No data yet"}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {s.outcomeCount.toLocaleString()} outcome records · {s.projects} projects
                </Typography>
              </>
            ) : (
              <Skeleton width={120} />
            )}
          </Stat>
        </Grid>
      </Grid>

      <Card>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, p: 2.5, pb: 1 }}>
          Projects under this program
        </Typography>
        {(projects.isFetching || activities.isFetching) && <LinearProgress />}
        {projects.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {projects.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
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
    </>
  );
}
