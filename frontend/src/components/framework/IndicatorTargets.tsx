"use client";

import * as React from "react";
import {
  Alert,
  Button,
  IconButton,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import { useDeleteTargetBaseline, useSaveTargetBaseline, useTargetsBaselines } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import { usePermissions } from "@/lib/permissions";
import type { ProjectKpi, Quarter, TargetBaseline, TargetBaselineType } from "@/types/framework";

const QUARTERS: Quarter[] = ["Q1", "Q2", "Q3", "Q4"];

interface Draft {
  id?: string;
  type: TargetBaselineType;
  year: string;
  quarter: Quarter | "";
  value: string;
}

const blank = (): Draft => ({
  type: "TARGET",
  year: String(new Date().getFullYear()),
  quarter: "",
  value: "",
});

const periodLabel = (t: TargetBaseline) => `${t.period.year}${t.period.quarter ? ` ${t.period.quarter}` : ""}`;

/**
 * The targets and baselines of one project indicator, or (given just a `kpiId`) of a KPI at
 * institution level, with no program or project (total rows). Everyone who may view targets
 * sees the list; adding and editing needs targets:enter / targets:edit, removing targets:delete.
 */
export function IndicatorTargets(props: { indicator: ProjectKpi } | { kpiId: string }) {
  const indicator = "indicator" in props ? props.indicator : null;
  const kpiId = indicator ? indicator.kpi.id : (props as { kpiId: string }).kpiId;
  const { has } = usePermissions();
  const canEnter = has("targets:enter");
  const canEdit = has("targets:edit");
  const canDelete = has("targets:delete");
  const rows = useTargetsBaselines(indicator?.project.id ?? null, kpiId);
  const save = useSaveTargetBaseline();
  const remove = useDeleteTargetBaseline();
  const [draft, setDraft] = React.useState<Draft>(blank);
  const editing = !!draft.id;
  const canWrite = editing ? canEdit : canEnter;
  const valid =
    Number.isInteger(Number(draft.year)) && draft.year !== "" && draft.value !== "" && !isNaN(Number(draft.value));

  function submit() {
    const existing = rows.data?.find((r) => r.id === draft.id);
    save.mutate(
      {
        id: draft.id,
        body: {
          type: draft.type,
          kpiId,
          programId: indicator?.program.id ?? null,
          projectId: indicator?.project.id ?? null,
          period: {
            year: Number(draft.year),
            quarter: draft.quarter || null,
            month: existing?.period.month ?? null,
          },
          admin: existing?.admin ?? null,
          disaggregate: existing?.disaggregate ?? {},
          value: Number(draft.value),
          datasetId: existing?.datasetId ?? null,
        },
      },
      { onSuccess: () => setDraft(blank()) },
    );
  }

  const sorted = [...(rows.data ?? [])].sort(
    (a, b) =>
      a.type.localeCompare(b.type) ||
      a.period.year - b.period.year ||
      (a.period.quarter ?? "").localeCompare(b.period.quarter ?? ""),
  );

  return (
    <Stack spacing={1.5}>
      <Typography variant="subtitle2">Targets and baselines</Typography>
      {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
      {rows.error && <Alert severity="error">{errorMessage(rows.error)}</Alert>}
      <Table size="small">
        <TableHead>
          <TableRow>
            <TableCell>Type</TableCell>
            <TableCell>Period</TableCell>
            <TableCell>Scope</TableCell>
            <TableCell align="right">Value</TableCell>
            {(canEdit || canDelete) && <TableCell align="right" />}
          </TableRow>
        </TableHead>
        <TableBody>
          {sorted.map((t) => {
            const scope = [
              ...Object.values(t.admin ?? {}),
              ...Object.entries(t.disaggregate ?? {}).map(([k, v]) => `${k}: ${v}`),
            ]
              .filter(Boolean)
              .join(", ");
            return (
              <TableRow key={t.id}>
                <TableCell>{t.type === "TARGET" ? "Target" : "Baseline"}</TableCell>
                <TableCell>{periodLabel(t)}</TableCell>
                <TableCell>{scope || "Total"}</TableCell>
                <TableCell align="right">{t.value ?? "—"}</TableCell>
                {(canEdit || canDelete) && (
                  <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                    {canEdit && (
                      <Tooltip title="Edit">
                        <IconButton
                          size="small"
                          onClick={() =>
                            setDraft({
                              id: t.id,
                              type: t.type,
                              year: String(t.period.year),
                              quarter: t.period.quarter ?? "",
                              value: String(t.value ?? ""),
                            })
                          }
                        >
                          <EditRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    )}
                    {canDelete && (
                      <Tooltip title="Remove">
                        <IconButton size="small" onClick={() => remove.mutate(t)} disabled={remove.isPending}>
                          <DeleteOutlineRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    )}
                  </TableCell>
                )}
              </TableRow>
            );
          })}
          {rows.data && sorted.length === 0 && (
            <TableRow>
              <TableCell colSpan={5}>
                <Typography variant="body2" color="text.secondary" sx={{ textAlign: "center" }}>
                  No targets or baselines yet.
                </Typography>
              </TableCell>
            </TableRow>
          )}
        </TableBody>
      </Table>
      {canEnter || canEdit ? (
        <Stack direction={{ xs: "column", sm: "row" }} spacing={1.5} sx={{ alignItems: { sm: "flex-start" } }}>
          <TextField
            select
            size="small"
            label="Type"
            value={draft.type}
            sx={{ minWidth: 120 }}
            onChange={(e) =>
              setDraft((d) => ({
                ...d,
                type: e.target.value as TargetBaselineType,
              }))
            }
          >
            <MenuItem value="TARGET">Target</MenuItem>
            <MenuItem value="BASELINE">Baseline</MenuItem>
          </TextField>
          <TextField
            size="small"
            label="Year"
            type="number"
            value={draft.year}
            sx={{ width: 110 }}
            onChange={(e) => setDraft((d) => ({ ...d, year: e.target.value }))}
          />
          <TextField
            select
            size="small"
            label="Quarter"
            value={draft.quarter}
            sx={{ width: 120 }}
            onChange={(e) =>
              setDraft((d) => ({
                ...d,
                quarter: e.target.value as Quarter | "",
              }))
            }
          >
            <MenuItem value="">
              <em>Whole year</em>
            </MenuItem>
            {QUARTERS.map((q) => (
              <MenuItem key={q} value={q}>
                {q}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            size="small"
            label="Value"
            type="number"
            value={draft.value}
            sx={{ flex: 1 }}
            onChange={(e) => setDraft((d) => ({ ...d, value: e.target.value }))}
          />
          <Button variant="outlined" onClick={submit} disabled={!canWrite || !valid || save.isPending}>
            {editing ? "Update" : "Add"}
          </Button>
          {editing && <Button onClick={() => setDraft(blank())}>Cancel</Button>}
        </Stack>
      ) : (
        <Typography variant="caption" color="text.secondary">
          View only: you do not have permission to add targets and baselines.
        </Typography>
      )}
    </Stack>
  );
}
