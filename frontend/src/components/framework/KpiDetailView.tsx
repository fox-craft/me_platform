"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Button,
  Card,
  CardHeader,
  Chip,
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
import CompareArrowsRoundedIcon from "@mui/icons-material/CompareArrowsRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { KpiSummary } from "@/components/kpi/compare/KpiCompare";
import { formatNumber } from "@/components/kpi/kpi-format";
import { KpiFormDialog } from "./KpiFormDialog";
import { useKpiDetail } from "@/lib/dashboard/queries";
import { useKpiOptions } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS, type LevelPerformance } from "@/types/dashboard";
import type { Kpi } from "@/types/framework";

/** Where the KPI is reported: the programs or projects, each with its own latest figure. */
function ReportedBy({
  title,
  subheader,
  rows,
  unit,
  hrefOf,
  emptyText,
}: {
  title: string;
  subheader: string;
  rows: LevelPerformance[];
  unit?: string | null;
  hrefOf: (row: LevelPerformance) => string;
  emptyText: string;
}) {
  return (
    <Card>
      <CardHeader title={title} subheader={subheader} slotProps={{ title: { variant: "h6" } }} />
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>{title.replace(/s$/, "")}</TableCell>
              <TableCell align="right">Value</TableCell>
              <TableCell align="right">Target</TableCell>
              <TableCell>Status</TableCell>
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
                  {row.value != null ? formatNumber(row.value, unit) : "—"}
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {row.target != null ? formatNumber(row.target, unit) : "—"}
                </TableCell>
                <TableCell>
                  <StatusChip status={KPI_STATUS_LABELS[row.status]} />
                </TableCell>
              </TableRow>
            ))}
            {rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={4}>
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

/** One KPI of the framework: its definition and figures, and the programs and projects reporting it. */
export function KpiDetailView({ kpiId }: { kpiId: string }) {
  const { has } = usePermissions();
  const detail = useKpiDetail(kpiId);
  // the registry entry, for editing
  const kpi = useKpiOptions<Kpi | undefined>({ select: (all) => all.find((k) => k.id === kpiId) });
  const [editing, setEditing] = React.useState(false);
  const d = detail.data;

  return (
    <Stack spacing={3}>
      <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 1 }}>
        <Button component={NextLink} href="/admin/framework/kpis" startIcon={<ArrowBackRoundedIcon />} size="small">
          KPI framework
        </Button>
        <Stack direction="row" spacing={1}>
          {has("dashboard:institutional-kpis:view") && (
            <Button
              variant="outlined"
              startIcon={<CompareArrowsRoundedIcon />}
              component={NextLink}
              href={`/dashboard/institutional-kpis/compare?kpiId=${kpiId}`}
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
      </Stack>

      {detail.error && <Alert severity="error">Could not load this KPI: {detail.error.message}</Alert>}
      {detail.isLoading && (
        <Stack spacing={2}>
          <Skeleton variant="rounded" height={132} />
          <Skeleton variant="rounded" height={110} />
        </Stack>
      )}

      {d && (
        <>
          {kpi.data && (kpi.data.donorRelevant || kpi.data.sensitive) && (
            <Box>
              <Stack direction="row" spacing={1}>
                {kpi.data.donorRelevant && <Chip size="small" label="Donor relevant" variant="outlined" />}
                {kpi.data.sensitive && <Chip size="small" label="Sensitive" color="warning" variant="outlined" />}
              </Stack>
            </Box>
          )}
          <KpiSummary detail={d} />
          <ReportedBy
            title="Programs"
            subheader="The programs this KPI is linked to, each on its own outcomes."
            rows={d.programs}
            unit={d.unit}
            hrefOf={(row) => `/admin/framework/programs/${row.id}`}
            emptyText="This KPI isn't linked to a program yet."
          />
          <ReportedBy
            title="Projects"
            subheader="The projects reporting this KPI, per program they report it under."
            rows={d.projects}
            unit={d.unit}
            hrefOf={(row) => `/admin/framework/projects/${row.id}`}
            emptyText="No project reports this KPI yet."
          />
        </>
      )}

      {editing && kpi.data && <KpiFormDialog kpi={kpi.data} onClose={() => setEditing(false)} />}
    </Stack>
  );
}
