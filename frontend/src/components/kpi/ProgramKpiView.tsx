"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Card,
  CardActionArea,
  Grid,
  Link,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableRow,
  Tooltip,
  Typography,
  useTheme,
} from "@mui/material";
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { Sparkline } from "./Sparkline";
import { KpiTrendChart } from "./KpiTrendChart";
import { YearSelect } from "./YearSelect";
import { byKpiId, formatNumber, headline, isPercentUnit, series, yearsLabel, yearsWithData } from "./kpi-format";
import { useProgram, useProgramKpis } from "@/lib/framework/queries";
import { useKpiTrends, useProjectSummaries } from "@/lib/dashboard/queries";
import { KPI_STATUS_LABELS, type KpiTrend } from "@/types/dashboard";

function KpiTableRow({
  trend,
  year,
  selected,
  onSelect,
  lineColor,
}: {
  trend: KpiTrend;
  year: number | null;
  selected: boolean;
  onSelect: () => void;
  lineColor: string;
}) {
  const point = headline(trend, year);
  return (
    <TableRow hover selected={selected} onClick={onSelect} sx={{ cursor: "pointer" }}>
      <TableCell sx={{ border: 0 }}>
        <Typography variant="caption" color="text.disabled" sx={{ whiteSpace: "nowrap" }}>
          {trend.kpiCode}
        </Typography>
      </TableCell>
      <TableCell sx={{ border: 0 }}>
        <Typography variant="body2">{trend.kpiName}</Typography>
        {point && year == null && (
          <Typography variant="caption" color="text.secondary">
            {point.year}
          </Typography>
        )}
      </TableCell>
      <TableCell sx={{ border: 0 }} align="right">
        {point?.value != null ? (
          <>
            <Typography variant="body2" sx={{ fontWeight: 700 }} className="tabular-nums" component="span">
              {formatNumber(point.value, trend.unit)}
            </Typography>{" "}
            <Typography variant="caption" color="text.secondary">
              {isPercentUnit(trend.unit) ? "" : (trend.unit ?? "")}
            </Typography>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">
            no data
          </Typography>
        )}
      </TableCell>
      <TableCell sx={{ border: 0 }} align="right">
        <Tooltip
          title={point?.progress != null ? `${point.progress.toFixed(0)}% of the way from baseline to target` : ""}
        >
          <Typography variant="caption" color="text.secondary">
            {point?.target != null ? `target ${formatNumber(point.target, trend.unit)}` : "no target"}
          </Typography>
        </Tooltip>
      </TableCell>
      <TableCell sx={{ border: 0 }}>
        <StatusChip status={KPI_STATUS_LABELS[point?.status ?? "NO_TARGET"]} />
      </TableCell>
      <TableCell sx={{ border: 0 }} align="right">
        <Sparkline data={series(trend)} color={lineColor} />
      </TableCell>
    </TableRow>
  );
}

/** Screen 2 — Program view: program-level KPI table, featured trend chart, project drill-down cards. */
export function ProgramKpiView({ programId }: { programId: string }) {
  const theme = useTheme();
  const [year, setYear] = React.useState<number | null>(null);
  const [selectedId, setSelectedId] = React.useState<string | null>(null);

  const program = useProgram(programId);
  const kpiIds = useProgramKpis(programId, { select: (links) => links.map((l) => l.kpi.id) });
  // the program's own outcomes: computed at program level, never summed from project cards
  const trends = useKpiTrends(kpiIds.data ?? [], { programId }, "YEARS");
  const trendMap = React.useMemo(() => byKpiId(trends.data ?? []), [trends.data]);
  const projects = useProjectSummaries({ programId, year: year ?? undefined });

  const years = React.useMemo(() => yearsWithData(trends.data), [trends.data]);
  const rows = trends.data ?? [];
  const selected = (selectedId && trendMap.get(selectedId)) || rows[0];
  const selectedPoint = headline(selected, year);
  const loadingRows = kpiIds.isLoading || ((kpiIds.data?.length ?? 0) > 0 && trends.isLoading);
  const error = program.error ?? kpiIds.error ?? trends.error;

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <Stack spacing={0.25}>
          <Typography variant="h5" sx={{ fontWeight: 700 }}>
            {program.data?.name ?? <Skeleton width={320} />}
          </Typography>
          {program.data?.summary && (
            <Typography variant="body2" color="text.secondary">
              {program.data.summary}
            </Typography>
          )}
        </Stack>
        <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
          <Typography variant="body2" color="text.secondary">
            {projects.data?.length ?? "…"} projects · {kpiIds.data?.length ?? "…"} KPIs
            {years.length ? ` · ${yearsLabel(years[years.length - 1], years[0])}` : ""}
          </Typography>
          <YearSelect years={years} value={year} onChange={setYear} />
        </Stack>
      </Stack>

      {error && <Alert severity="error">{error.message}</Alert>}

      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 8 }}>
          <Stack spacing={3}>
            <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
              <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                  Program KPIs — {year ?? "latest year with data"}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  computed at program level from its own outcomes
                </Typography>
              </Stack>
              {loadingRows ? (
                <Stack spacing={1}>
                  {Array.from({ length: 5 }, (_, i) => (
                    <Skeleton key={i} height={36} />
                  ))}
                </Stack>
              ) : rows.length === 0 ? (
                <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
                  No KPIs are linked to this program yet.
                </Typography>
              ) : (
                <Table size="small">
                  <TableBody>
                    {rows.map((trend) => (
                      <KpiTableRow
                        key={trend.kpiId}
                        trend={trend}
                        year={year}
                        selected={trend.kpiId === selected?.kpiId}
                        onSelect={() => setSelectedId(trend.kpiId)}
                        lineColor={theme.palette.statusOnTrack.dark}
                      />
                    ))}
                  </TableBody>
                </Table>
              )}
            </Card>

            {selected && (
              <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                  <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                    {selected.kpiCode} — {selected.kpiName}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    yearly {selected.unit ?? "values"} · dashed line = target
                  </Typography>
                </Stack>
                {series(selected).length >= 2 ? (
                  <KpiTrendChart
                    data={series(selected)}
                    target={selectedPoint?.target ?? undefined}
                    isPercent={isPercentUnit(selected.unit)}
                  />
                ) : (
                  <Typography variant="body2" color="text.secondary" sx={{ py: 3 }}>
                    Not enough years of data to draw a trend yet.
                  </Typography>
                )}
                <Typography variant="caption" color="text.disabled" sx={{ mt: 1, display: "block" }}>
                  Select any KPI row above to feature its trend here.
                </Typography>
              </Card>
            )}
          </Stack>
        </Grid>

        <Grid size={{ xs: 12, md: 4 }}>
          <Stack spacing={1.5}>
            <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center" }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                Projects
              </Typography>
              <Typography variant="caption" color="text.secondary">
                select to drill down
              </Typography>
            </Stack>

            {projects.error && <Alert severity="error">Could not load the projects: {projects.error.message}</Alert>}
            {projects.isLoading &&
              Array.from({ length: 3 }, (_, i) => <Skeleton key={i} variant="rounded" height={72} />)}

            {(projects.data ?? []).map((project) => (
              <Card key={project.projectId} variant="outlined">
                <CardActionArea
                  component={NextLink}
                  href={`/dashboard/program-kpis/${programId}/${project.projectId}`}
                  sx={{ p: 2 }}
                >
                  <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                    <Stack spacing={0.5} sx={{ minWidth: 0 }}>
                      <Typography variant="body2" sx={{ fontWeight: 700 }} noWrap>
                        {project.code} · {project.name}
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {project.kpiIds.length} KPIs ·{" "}
                        {yearsLabel(project.firstYear, project.lastYear) ?? "no data yet"}
                        {project.onTrack + project.atRisk + project.offTrack > 0 &&
                          ` · ${project.onTrack} on track, ${project.atRisk} at risk, ${project.offTrack} off track`}
                      </Typography>
                    </Stack>
                    <Stack direction="row" spacing={1} sx={{ flexShrink: 0, alignItems: "center" }}>
                      <StatusChip status={KPI_STATUS_LABELS[project.status]} />
                      <ChevronRightRoundedIcon fontSize="small" color="action" />
                    </Stack>
                  </Stack>
                </CardActionArea>
              </Card>
            ))}
            {projects.data?.length === 0 && (
              <Typography variant="body2" color="text.secondary">
                No projects report under this program yet.
              </Typography>
            )}

            <Box
              sx={{
                p: 2,
                borderRadius: 2,
                bgcolor: "statusOnTrack.light",
                border: "1px solid",
                borderColor: "divider",
              }}
            >
              <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
                Program figures come from the program&apos;s own outcomes. The project cards do not sum to the program
                figure — by design. A project&apos;s status is its weakest KPI with a target.
              </Typography>
            </Box>
          </Stack>
        </Grid>
      </Grid>
    </Stack>
  );
}
