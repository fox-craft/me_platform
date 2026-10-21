"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Button,
  Card,
  CardHeader,
  IconButton,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import LinkOffRoundedIcon from "@mui/icons-material/LinkOffRounded";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { useKpiOptions, useLinkProgramKpi, useProgramKpis, useUnlinkProgramKpi } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";
import { AGGREGATION_LABELS, type Kpi, type ProgramKpi, type Ref } from "@/types/framework";

/**
 * The KPIs a program reports (its indicators). A project can only report a KPI under a program
 * that has it linked here; linking and unlinking needs mappings:edit.
 */
export function ProgramKpisSection({ programId }: { programId: string }) {
  const { has } = usePermissions();
  const canEdit = has("mappings:edit");
  const links = useProgramKpis(programId);
  const registry = useKpiOptions<Map<string, Kpi>>({ select: (all) => new Map(all.map((k) => [k.id, k])) });
  const linkedIds = new Set((links.data ?? []).map((l) => l.kpi.id));
  const available = useKpiOptions<Ref[]>({
    select: (kpis) => kpis.filter((k) => !linkedIds.has(k.id)).map(({ id, code, name }) => ({ id, code, name })),
    enabled: canEdit,
  });
  const link = useLinkProgramKpi();
  const unlink = useUnlinkProgramKpi();
  const [picked, setPicked] = React.useState<Ref | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  const rows = [...(links.data ?? [])].sort((a, b) =>
    a.kpi.code.localeCompare(b.kpi.code, undefined, { numeric: true }),
  );
  const remove = (l: ProgramKpi) =>
    setConfirm({
      title: `Unlink ${l.kpi.code} from this program?`,
      message: "Projects can no longer report it under this program; their recorded outcomes are kept.",
      confirmLabel: "Unlink",
      destructive: true,
      onConfirm: () => unlink.mutateAsync(l).catch(() => {}),
    });

  return (
    <Card>
      <CardHeader
        title="KPIs"
        subheader="The KPIs this program reports. Its projects can report these as indicators."
        slotProps={{ title: { variant: "h6" } }}
      />
      {canEdit && (
        <Stack direction="row" spacing={1} sx={{ px: 2, pb: 2 }}>
          <Autocomplete
            options={available.data ?? []}
            loading={available.isLoading}
            value={picked}
            onChange={(_, v) => setPicked(v)}
            getOptionLabel={(k) => `${k.code} · ${k.name}`}
            isOptionEqualToValue={(a, b) => a.id === b.id}
            renderInput={(params) => <TextField {...params} size="small" label="Link a KPI" />}
            sx={{ flex: 1, maxWidth: 560 }}
          />
          <Button
            variant="contained"
            disabled={!picked || link.isPending}
            onClick={() => picked && link.mutate({ programId, kpiId: picked.id }, { onSuccess: () => setPicked(null) })}
          >
            Link
          </Button>
        </Stack>
      )}
      {(links.isFetching || link.isPending || unlink.isPending) && <LinearProgress />}
      {links.error && (
        <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
          {links.error.message}
        </Alert>
      )}
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>KPI</TableCell>
              <TableCell>Category</TableCell>
              <TableCell>Unit</TableCell>
              <TableCell>Aggregation</TableCell>
              {canEdit && <TableCell align="right" />}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((l) => {
              const kpi = registry.data?.get(l.kpi.id);
              return (
                <TableRow key={l.id} hover>
                  <TableCell sx={{ maxWidth: 380 }}>
                    <Typography variant="body2" sx={{ fontWeight: 600 }}>
                      {l.kpi.code}
                    </Typography>
                    <Typography variant="caption" color="text.secondary">
                      {l.kpi.name}
                    </Typography>
                  </TableCell>
                  <TableCell>{kpi?.category || "—"}</TableCell>
                  <TableCell>{kpi?.unit || "—"}</TableCell>
                  <TableCell>{kpi ? AGGREGATION_LABELS[kpi.aggregationMethod] : "—"}</TableCell>
                  {canEdit && (
                    <TableCell align="right">
                      <Tooltip title="Unlink">
                        <IconButton size="small" onClick={() => remove(l)}>
                          <LinkOffRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  )}
                </TableRow>
              );
            })}
            {links.data?.length === 0 && (
              <TableRow>
                <TableCell colSpan={5}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                    No KPIs linked yet.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </Card>
  );
}
