"use client";

import * as React from "react";
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  FormHelperText,
  MenuItem,
  Stack,
  Switch,
  TextField,
} from "@mui/material";
import { useSaveKpi } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import { AGGREGATION_LABELS, type AggregationMethod, type Kpi, type KpiRequest } from "@/types/framework";

/** Create or edit a KPI of the framework. Mounted per open, so the form starts from `kpi`. */
export function KpiFormDialog({ kpi, onClose }: { kpi: Kpi | null; onClose: () => void }) {
  const save = useSaveKpi();
  const [form, setForm] = React.useState<KpiRequest>(() => ({
    code: kpi?.code ?? "",
    name: kpi?.name ?? "",
    details: kpi?.details ?? "",
    category: kpi?.category ?? "",
    unit: kpi?.unit ?? "",
    aggregationMethod: kpi?.aggregationMethod ?? "SUM",
    donorRelevant: kpi?.donorRelevant ?? false,
    sensitive: kpi?.sensitive ?? false,
  }));
  const set = <K extends keyof KpiRequest>(key: K, value: KpiRequest[K]) => setForm((f) => ({ ...f, [key]: value }));

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{kpi ? `Edit ${kpi.code}` : "New KPI"}</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Code"
              value={form.code}
              onChange={(e) => set("code", e.target.value)}
              placeholder="KPI 4a"
              required
              sx={{ minWidth: 160 }}
            />
            <TextField
              label="Name"
              value={form.name}
              onChange={(e) => set("name", e.target.value)}
              required
              fullWidth
            />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Category"
              value={form.category}
              onChange={(e) => set("category", e.target.value)}
              fullWidth
            />
            <TextField
              label="Unit"
              value={form.unit}
              onChange={(e) => set("unit", e.target.value)}
              placeholder="farmers, ha, %"
              fullWidth
            />
          </Stack>
          <TextField
            select
            label="Aggregation method"
            value={form.aggregationMethod}
            onChange={(e) => set("aggregationMethod", e.target.value as AggregationMethod)}
            helperText="How values combine across projects, areas and periods."
            fullWidth
          >
            {Object.entries(AGGREGATION_LABELS).map(([value, label]) => (
              <MenuItem key={value} value={value}>
                {label}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            label="Definition / details"
            value={form.details}
            onChange={(e) => set("details", e.target.value)}
            multiline
            minRows={3}
            fullWidth
          />
          <Box>
            <FormControlLabel
              control={<Switch checked={form.donorRelevant} onChange={(e) => set("donorRelevant", e.target.checked)} />}
              label="Donor relevant"
            />
            <FormHelperText sx={{ mt: -0.5, ml: 6 }}>Visible to donor users.</FormHelperText>
          </Box>
          <Box>
            <FormControlLabel
              control={<Switch checked={form.sensitive} onChange={(e) => set("sensitive", e.target.checked)} />}
              label="Fed by personal beneficiary data"
            />
            <FormHelperText sx={{ mt: -0.5, ml: 6 }}>
              Only users allowed to see sensitive data see its breakdowns (sex, age, …); others see totals.
            </FormHelperText>
          </Box>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          disabled={save.isPending || !form.code.trim() || !form.name.trim()}
          onClick={() => save.mutate({ id: kpi?.id, body: form }, { onSuccess: onClose })}
        >
          {save.isPending ? "Saving…" : kpi ? "Save changes" : "Create KPI"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
