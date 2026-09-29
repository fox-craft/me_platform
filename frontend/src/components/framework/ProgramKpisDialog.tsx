"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  IconButton,
  LinearProgress,
  List,
  ListItem,
  ListItemText,
  Stack,
  TextField,
  Tooltip,
} from "@mui/material";
import LinkOffRoundedIcon from "@mui/icons-material/LinkOffRounded";
import { useKpiOptions, useLinkProgramKpi, useProgramKpis, useUnlinkProgramKpi } from "@/lib/framework/queries";
import type { Program, Ref } from "@/types/framework";

/**
 * The KPIs a program reports. A project can only report a KPI (as one of its indicators)
 * under a program that has it linked here.
 */
export function ProgramKpisDialog({
  program,
  canEdit,
  onClose,
}: {
  program: Program;
  canEdit: boolean;
  onClose: () => void;
}) {
  const links = useProgramKpis(program.id);
  // select: KPIs not yet linked, derived from the cached KPI options and this program's links
  const linkedIds = new Set((links.data ?? []).map((l) => l.kpi.id));
  const available = useKpiOptions({
    select: (kpis) => kpis.filter((k) => !linkedIds.has(k.id)).map(({ id, code, name }) => ({ id, code, name })),
    enabled: canEdit,
  });
  const link = useLinkProgramKpi();
  const unlink = useUnlinkProgramKpi();
  const [picked, setPicked] = React.useState<Ref | null>(null);

  return (
    <Dialog open onClose={onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>KPIs of {program.code}</DialogTitle>
      <DialogContent dividers>
        <DialogContentText variant="body2" sx={{ mb: 2 }}>
          {program.name}. Projects of this program can report the KPIs linked here.
        </DialogContentText>
        {canEdit && (
          <Stack direction="row" spacing={1} sx={{ mb: 2 }}>
            <Autocomplete
              options={available.data ?? []}
              loading={available.isLoading}
              value={picked}
              onChange={(_, v) => setPicked(v)}
              getOptionLabel={(k) => `${k.code} · ${k.name}`}
              isOptionEqualToValue={(a, b) => a.id === b.id}
              renderInput={(params) => <TextField {...params} size="small" label="Add a KPI" />}
              sx={{ flex: 1 }}
            />
            <Button
              variant="contained"
              disabled={!picked || link.isPending}
              onClick={() =>
                picked && link.mutate({ programId: program.id, kpiId: picked.id }, { onSuccess: () => setPicked(null) })
              }
            >
              Link
            </Button>
          </Stack>
        )}
        {links.isFetching && <LinearProgress />}
        {links.error && <Alert severity="error">{links.error.message}</Alert>}
        <List dense>
          {(links.data ?? []).map((l) => (
            <ListItem
              key={l.id}
              divider
              secondaryAction={
                canEdit && (
                  <Tooltip title="Unlink">
                    <IconButton edge="end" size="small" disabled={unlink.isPending} onClick={() => unlink.mutate(l)}>
                      <LinkOffRoundedIcon fontSize="small" />
                    </IconButton>
                  </Tooltip>
                )
              }
            >
              <ListItemText primary={l.kpi.code} secondary={l.kpi.name} />
            </ListItem>
          ))}
          {links.data?.length === 0 && <ListItemText secondary="No KPIs linked yet." />}
        </List>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose}>Close</Button>
      </DialogActions>
    </Dialog>
  );
}
