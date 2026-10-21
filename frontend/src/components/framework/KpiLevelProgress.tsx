"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Card,
  CardHeader,
  IconButton,
  Link,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
  useTheme,
} from "@mui/material";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { Sparkline } from "@/components/kpi/Sparkline";
import { formatNumber } from "@/components/kpi/kpi-format";
import { StatusSummary } from "./StatusSummary";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS, type LevelPerformance } from "@/types/dashboard";

/** A level's yearly values with outcomes, as the sparkline's series. */
const yearly = (row: LevelPerformance) =>
  row.points
    .filter((p) => p.value != null && p.outcomeCount > 0)
    .map((p) => ({ year: p.year, value: p.value as number }));

function KpiLevelProgress({
  title,
  subheader,
  entity,
  rows,
  unit,
  hrefOf,
  dashboardHrefOf,
  emptyText,
}: {
  title: string;
  subheader: string;
  /** "Program" or "Project" */
  entity: string;
  rows: LevelPerformance[];
  unit?: string | null;
  hrefOf: (row: LevelPerformance) => string;
  dashboardHrefOf: (row: LevelPerformance) => string;
  emptyText: string;
}) {
  const theme = useTheme();
  const { has } = usePermissions();
  const canOpenDashboard = has("dashboard:program-kpis:view");
  return (
    <Card>
      <CardHeader
        title={title}
        subheader={subheader}
        slotProps={{ title: { variant: "h6" } }}
        action={<StatusSummary statuses={rows.map((r) => r.status)} />}
      />
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>{entity}</TableCell>
              <TableCell align="right">Baseline</TableCell>
              <TableCell align="right">Value</TableCell>
              <TableCell align="right">Target</TableCell>
              <TableCell align="right">Progress</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Trend</TableCell>
              {canOpenDashboard && <TableCell align="right" />}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={`${row.id}:${row.programId ?? ""}`} hover>
                <TableCell sx={{ maxWidth: 380 }}>
                  <Link component={NextLink} href={hrefOf(row)} underline="hover" sx={{ fontWeight: 600 }}>
                    {row.name}
                  </Link>
                  <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                    {row.code}
                    {row.programCode ? ` · under ${row.programCode}` : ""}
                    {row.year != null ? ` · ${row.year}` : ""}
                  </Typography>
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {row.baseline != null ? formatNumber(row.baseline, unit) : "—"}
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {row.value != null ? (
                    <Typography variant="body2" sx={{ fontWeight: 700 }} component="span">
                      {formatNumber(row.value, unit)}
                    </Typography>
                  ) : (
                    "—"
                  )}
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {row.target != null ? formatNumber(row.target, unit) : "—"}
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {row.progress != null ? (
                    <Tooltip title="Of the way from baseline to target">
                      <span>{row.progress.toFixed(0)}%</span>
                    </Tooltip>
                  ) : (
                    "—"
                  )}
                </TableCell>
                <TableCell>
                  <StatusChip status={KPI_STATUS_LABELS[row.status]} />
                </TableCell>
                <TableCell align="right">
                  <Sparkline data={yearly(row)} color={theme.palette.statusOnTrack.dark} />
                </TableCell>
                {canOpenDashboard && (
                  <TableCell align="right">
                    <Tooltip title={`${entity} dashboard`}>
                      <IconButton size="small" component={NextLink} href={dashboardHrefOf(row)}>
                        <InsightsRoundedIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                )}
              </TableRow>
            ))}
            {rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={canOpenDashboard ? 8 : 7}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                    {emptyText}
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

/** The programs this KPI is linked to, each on its own outcomes. */
export function KpiProgramsProgress({ rows, unit }: { rows: LevelPerformance[]; unit?: string | null }) {
  return (
    <KpiLevelProgress
      title="Programs"
      subheader="The programs this KPI is linked to, each on its own outcomes, in its latest year with data."
      entity="Program"
      rows={rows}
      unit={unit}
      hrefOf={(row) => `/admin/framework/programs/${row.id}`}
      dashboardHrefOf={(row) => `/dashboard/programs/${row.id}`}
      emptyText="This KPI isn't linked to a program yet."
    />
  );
}

/** The projects reporting this KPI, per program they report it under. */
export function KpiProjectsProgress({ rows, unit }: { rows: LevelPerformance[]; unit?: string | null }) {
  return (
    <KpiLevelProgress
      title="Projects"
      subheader="The projects reporting this KPI, per program they report it under, in its latest year with data."
      entity="Project"
      rows={rows}
      unit={unit}
      hrefOf={(row) => `/admin/framework/projects/${row.id}`}
      dashboardHrefOf={(row) => `/dashboard/programs/${row.programId ?? ""}/${row.id}`}
      emptyText="No project reports this KPI yet."
    />
  );
}
