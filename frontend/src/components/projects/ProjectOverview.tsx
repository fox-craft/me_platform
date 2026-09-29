"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Button,
  Card,
  CardHeader,
  Chip,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
  useTheme,
} from "@mui/material";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { ProjectProgressSummary } from "@/components/framework/ProjectProgressSummary";
import { ProjectActivitiesSection } from "@/components/framework/ProjectActivitiesSection";
import { Sparkline } from "@/components/kpi/Sparkline";
import { formatNumber, headline, isPercentUnit, series, yearsLabel } from "@/components/kpi/kpi-format";
import { useKpiTrends, useProjectSummaries } from "@/lib/dashboard/queries";
import { useProgramOptions, useProject } from "@/lib/framework/queries";
import { KPI_STATUS_LABELS } from "@/types/dashboard";

/**
 * A project: its programs, activity-based progress and budget use, where each of its KPIs stands
 * (latest year with data, from the project's own outcomes) and its activities.
 */
export function ProjectOverview({ projectId }: { projectId: string }) {
  const theme = useTheme();
  const project = useProject(projectId);
  const summary = useProjectSummaries({ projectId }, { select: (list) => list[0] ?? null });
  const programs = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((p) => [p.id, p])) as Record<string, { code: string; name: string }>,
  });
  const trends = useKpiTrends(summary.data?.kpiIds ?? [], { projectId }, "YEARS");
  const p = project.data;
  const s = summary.data;

  return (
    <Stack spacing={3}>
      <PageHeader
        title={p ? p.name : "…"}
        description={
          p ? [p.code, p.summary, yearsLabel(s?.firstYear, s?.lastYear)].filter(Boolean).join(" · ") : undefined
        }
        action={s && <StatusChip status={KPI_STATUS_LABELS[s.status]} />}
      />
      {project.error && <Alert severity="error">{project.error.message}</Alert>}

      {s && s.programIds.length > 0 && (
        <Stack
          direction="row"
          spacing={1}
          sx={{ alignItems: "center", flexWrap: "wrap", gap: 1, mt: "-8px !important" }}
        >
          <Typography variant="body2" color="text.secondary">
            Reports under
          </Typography>
          {s.programIds.map((id) => (
            <Chip
              key={id}
              size="small"
              variant="outlined"
              label={programs.data?.[id] ? `${programs.data[id].code} · ${programs.data[id].name}` : "…"}
              component={NextLink}
              href={`/programs/${id}`}
              clickable
            />
          ))}
        </Stack>
      )}

      <ProjectProgressSummary projectId={projectId} currency={p?.currency} />

      <Card>
        <CardHeader
          title="KPIs"
          subheader="Where each indicator stands in its latest year with data, from this project's outcomes."
          slotProps={{ title: { variant: "h6" } }}
          action={
            s &&
            s.programIds.length > 0 && (
              <Stack direction="row" spacing={1}>
                {s.programIds.map((id) => (
                  <Button
                    key={id}
                    size="small"
                    startIcon={<InsightsRoundedIcon />}
                    component={NextLink}
                    href={`/dashboard/program-kpis/${id}/${projectId}`}
                  >
                    {s.programIds.length > 1 ? `${programs.data?.[id]?.code ?? ""} dashboard` : "KPI dashboard"}
                  </Button>
                ))}
              </Stack>
            )
          }
        />
        {(summary.isFetching || trends.isFetching) && <LinearProgress />}
        {trends.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {trends.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                <TableCell>KPI</TableCell>
                <TableCell align="right">Value</TableCell>
                <TableCell align="right">Target</TableCell>
                <TableCell>Status</TableCell>
                <TableCell align="right">Trend</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(trends.data ?? []).map((trend) => {
                const point = headline(trend, null);
                return (
                  <TableRow key={trend.kpiId} hover>
                    <TableCell sx={{ maxWidth: 360 }}>
                      <Typography variant="body2">{trend.kpiName}</Typography>
                      <Typography variant="caption" color="text.secondary">
                        {trend.kpiCode}
                        {point ? ` · ${point.year}` : ""}
                      </Typography>
                    </TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {point?.value != null ? (
                        <>
                          <Typography variant="body2" sx={{ fontWeight: 700 }} component="span">
                            {formatNumber(point.value, trend.unit)}
                          </Typography>{" "}
                          <Typography variant="caption" color="text.secondary">
                            {isPercentUnit(trend.unit) ? "" : (trend.unit ?? "")}
                          </Typography>
                        </>
                      ) : (
                        "—"
                      )}
                    </TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {point?.target != null ? formatNumber(point.target, trend.unit) : "—"}
                    </TableCell>
                    <TableCell>
                      <StatusChip status={KPI_STATUS_LABELS[point?.status ?? "NO_TARGET"]} />
                    </TableCell>
                    <TableCell align="right">
                      <Sparkline data={series(trend)} color={theme.palette.statusOnTrack.dark} />
                    </TableCell>
                  </TableRow>
                );
              })}
              {s === null && (
                <TableRow>
                  <TableCell colSpan={5}>
                    <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                      This project doesn&apos;t report any KPIs yet.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      <ProjectActivitiesSection projectId={projectId} currency={p?.currency} />
    </Stack>
  );
}
