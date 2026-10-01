"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Button,
  Card,
  CardHeader,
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
import { StatusChip } from "@/components/common/StatusChip";
import { Sparkline } from "@/components/kpi/Sparkline";
import { formatNumber, headline, isPercentUnit, series } from "@/components/kpi/kpi-format";
import { useKpiTrends, useProjectSummaries } from "@/lib/dashboard/queries";
import { useProgramOptions } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS } from "@/types/dashboard";

/**
 * Where each of the project's KPIs stands (latest year with data, from the project's own
 * outcomes), with a link to its dashboard under each program it reports to.
 */
export function ProjectKpiStatusSection({ projectId }: { projectId: string }) {
  const theme = useTheme();
  const { has } = usePermissions();
  const summary = useProjectSummaries({ projectId }, { select: (list) => list[0] ?? null });
  const programCodes = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((p) => [p.id, p.code])) as Record<string, string>,
  });
  const trends = useKpiTrends(summary.data?.kpiIds ?? [], { projectId: [projectId] }, "YEARS");
  const s = summary.data;

  return (
    <Card>
      <CardHeader
        title="KPI status"
        subheader="Where each indicator stands in its latest year with data, from this project's outcomes."
        slotProps={{ title: { variant: "h6" } }}
        action={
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
              const point = headline(trend);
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
  );
}
