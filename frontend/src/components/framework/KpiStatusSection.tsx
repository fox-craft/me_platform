"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Card,
  CardHeader,
  LinearProgress,
  Link,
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
import { StatusChip } from "@/components/common/StatusChip";
import { Sparkline } from "@/components/kpi/Sparkline";
import { formatNumber, headline, isPercentUnit, series } from "@/components/kpi/kpi-format";
import { StatusSummary } from "./StatusSummary";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS, type KpiTrend } from "@/types/dashboard";

/**
 * Where each KPI stands in its latest year with data (value, target, status, trend), with the
 * status counts at the top right. Shared by the project and program pages, each passing the
 * trends of its own outcomes.
 */
export function KpiStatusSection({
  title = "KPI status",
  subheader,
  trends,
  loading,
  fetching,
  error,
  actions,
  emptyText,
}: {
  title?: string;
  subheader: string;
  trends: KpiTrend[] | undefined;
  loading: boolean;
  fetching: boolean;
  error?: Error | null;
  actions?: React.ReactNode;
  emptyText: string;
}) {
  const theme = useTheme();
  const { has } = usePermissions();
  const rows = trends ?? [];

  return (
    <Card>
      <CardHeader
        title={title}
        subheader={subheader}
        slotProps={{ title: { variant: "h6" } }}
        action={
          <Stack spacing={0.5} sx={{ alignItems: "flex-end" }}>
            <StatusSummary statuses={rows.map((t) => headline(t)?.status ?? "NO_TARGET")} />
            {actions}
          </Stack>
        }
      />
      {fetching && <LinearProgress />}
      {error && (
        <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
          {error.message}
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
            {rows.map((trend) => {
              const point = headline(trend);
              return (
                <TableRow key={trend.kpiId} hover>
                  <TableCell sx={{ maxWidth: 360 }}>
                    {has("dashboard:compare:view") ? (
                      <Link
                        component={NextLink}
                        href={`/dashboard/compare?kpiId=${trend.kpiId}`}
                        underline="hover"
                        variant="body2"
                        sx={{ color: "text.primary" }}
                      >
                        {trend.kpiName}
                      </Link>
                    ) : (
                      <Typography variant="body2">{trend.kpiName}</Typography>
                    )}
                    <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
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
            {!loading && rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={5}>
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
