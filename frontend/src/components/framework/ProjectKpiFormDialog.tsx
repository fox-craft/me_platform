"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { KeyValueEditor } from "./KeyValueEditor";
import { useKpiOptions, useProgramKpis, useProgramOptions, useSaveProjectKpi } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import {
  AGGREGATION_LABELS,
  COUNT_BASED,
  type AggregationMethod,
  type Kpi,
  type ProjectKpi,
  type ProjectKpiRequest,
  type Ref,
} from "@/types/framework";

const ADMIN_KEYS = ["admin0_en", "region", "admin1_en"];

/**
 * A project indicator: a KPI the project reports under one of its programs, with the Kobo
 * survey block its data comes from and how the pipeline extracts values (value question,
 * disaggregations, admin areas, filters).
 */
export function ProjectKpiFormDialog({
  projectId,
  indicator,
  onClose,
}: {
  projectId: string;
  indicator: ProjectKpi | null;
  onClose: () => void;
}) {
  const save = useSaveProjectKpi();
  const programs = useProgramOptions();
  const cfg = indicator?.disaggregatorConfig;
  const [form, setForm] = React.useState<ProjectKpiRequest>(() => ({
    projectId,
    programId: indicator?.program.id ?? "",
    kpiId: indicator?.kpi.id ?? "",
    localIndicators: indicator?.localIndicators ?? [],
    localOutcomes: indicator?.localOutcomes ?? [],
    dataSourceConfig: indicator?.dataSourceConfig ?? null,
    assetUid: indicator?.assetUid ?? "",
    blockKey: indicator?.blockKey ?? "",
    valueQuestion: indicator?.valueQuestion ?? "",
    disaggregatorConfig: {
      disaggregatorMappings: cfg?.disaggregatorMappings ?? {},
      aggregateMethod: cfg?.aggregateMethod ?? null,
      adminMappings: cfg?.adminMappings ?? {},
      filterMappings: cfg?.filterMappings ?? {},
    },
  }));
  const set = <K extends keyof ProjectKpiRequest>(key: K, value: ProjectKpiRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));
  const setCfg = (patch: Partial<NonNullable<ProjectKpiRequest["disaggregatorConfig"]>>) =>
    setForm((f) => ({ ...f, disaggregatorConfig: { ...f.disaggregatorConfig, ...patch } }));

  // only KPIs linked to the chosen program can be reported under it
  const programKpis = useProgramKpis(form.programId || undefined, {
    select: (links) => links.map((l) => l.kpi),
  });
  // the KPI's own aggregation method, from the cached KPI list
  const kpiMethods = useKpiOptions({
    select: (kpis: Kpi[]) =>
      Object.fromEntries(kpis.map((k) => [k.id, k.aggregationMethod])) as Record<string, AggregationMethod>,
  });
  const method: AggregationMethod | undefined =
    form.disaggregatorConfig?.aggregateMethod ?? kpiMethods.data?.[form.kpiId];
  const countBased = !!method && COUNT_BASED.includes(method);
  const needsValue = !!form.blockKey && !!method && !countBased;

  function submit() {
    const body: ProjectKpiRequest = {
      ...form,
      assetUid: form.assetUid || null,
      blockKey: form.blockKey || null,
      valueQuestion: countBased ? null : form.valueQuestion || null,
    };
    save.mutate({ id: indicator?.id, body }, { onSuccess: onClose });
  }

  const kpiOptions: Ref[] = programKpis.data ?? [];

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="md" fullWidth scroll="paper">
      <DialogTitle>{indicator ? `Edit indicator ${indicator.kpi.code}` : "Add indicator"}</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2.5}>
          {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              select
              label="Program"
              value={form.programId}
              onChange={(e) => setForm((f) => ({ ...f, programId: e.target.value, kpiId: "" }))}
              required
              fullWidth
            >
              {(programs.data ?? []).map((p) => (
                <MenuItem key={p.id} value={p.id}>
                  {p.code} · {p.name}
                </MenuItem>
              ))}
            </TextField>
            <Autocomplete
              options={kpiOptions}
              value={kpiOptions.find((k) => k.id === form.kpiId) ?? null}
              onChange={(_, k) => set("kpiId", k?.id ?? "")}
              getOptionLabel={(k) => `${k.code} · ${k.name}`}
              isOptionEqualToValue={(a, b) => a.id === b.id}
              disabled={!form.programId}
              loading={programKpis.isLoading}
              noOptionsText="No KPIs linked to this program (link them under Programs)"
              renderInput={(params) => <TextField {...params} label="KPI" required />}
              fullWidth
            />
          </Stack>
          <Autocomplete
            multiple
            freeSolo
            options={[]}
            value={form.localIndicators}
            onChange={(_, v) => set("localIndicators", v as string[])}
            renderValue={(items, getItemProps) =>
              items.map((item, index) => {
                const { key, ...rest } = getItemProps({ index });
                return <Chip key={key} size="small" label={item} {...rest} />;
              })
            }
            renderInput={(params) => (
              <TextField
                {...params}
                label="Local indicators"
                helperText="The project's own wording; press Enter to add."
              />
            )}
          />
          <Autocomplete
            multiple
            freeSolo
            options={[]}
            value={form.localOutcomes}
            onChange={(_, v) => set("localOutcomes", v as string[])}
            renderValue={(items, getItemProps) =>
              items.map((item, index) => {
                const { key, ...rest } = getItemProps({ index });
                return <Chip key={key} size="small" label={item} {...rest} />;
              })
            }
            renderInput={(params) => <TextField {...params} label="Local outcomes" helperText="Press Enter to add." />}
          />

          <Divider />
          <Typography variant="subtitle2">Kobo data source</Typography>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Asset UID"
              value={form.assetUid ?? ""}
              onChange={(e) => set("assetUid", e.target.value)}
              helperText="The project's Kobo form."
              fullWidth
            />
            <TextField
              label="Block key"
              value={form.blockKey ?? ""}
              onChange={(e) => set("blockKey", e.target.value)}
              helperText="The survey section for this KPI, e.g. kpi_4a."
              fullWidth
            />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              select
              label="Aggregation"
              value={form.disaggregatorConfig?.aggregateMethod ?? ""}
              onChange={(e) => setCfg({ aggregateMethod: (e.target.value || null) as AggregationMethod | null })}
              helperText={
                kpiMethods.data?.[form.kpiId]
                  ? `The KPI's default is ${AGGREGATION_LABELS[kpiMethods.data[form.kpiId]]}.`
                  : "Overrides the KPI's method for this project."
              }
              fullWidth
            >
              <MenuItem value="">
                <em>KPI default</em>
              </MenuItem>
              {Object.entries(AGGREGATION_LABELS).map(([v, l]) => (
                <MenuItem key={v} value={v}>
                  {l}
                </MenuItem>
              ))}
            </TextField>
            <TextField
              label="Value question"
              value={countBased ? "" : (form.valueQuestion ?? "")}
              onChange={(e) => set("valueQuestion", e.target.value)}
              disabled={countBased}
              required={needsValue}
              error={needsValue && !form.valueQuestion}
              helperText={
                countBased ? "Not used: count based methods count submissions." : "The question holding the value."
              }
              fullWidth
            />
          </Stack>
          <Box>
            <KeyValueEditor
              label="Disaggregations"
              help="Breakdown name → question key, e.g. sex → rsp_sex."
              value={form.disaggregatorConfig?.disaggregatorMappings ?? {}}
              onChange={(v) => setCfg({ disaggregatorMappings: v })}
              keyLabel="Disaggregate"
            />
          </Box>
          <KeyValueEditor
            label="Admin areas"
            help="Admin level → question key."
            value={form.disaggregatorConfig?.adminMappings ?? {}}
            onChange={(v) => setCfg({ adminMappings: v })}
            fixedKeys={ADMIN_KEYS}
            keyLabel="Level"
          />
          <KeyValueEditor
            label="Filters"
            help="Only submissions where the question has this value count, e.g. consent → yes."
            value={form.disaggregatorConfig?.filterMappings ?? {}}
            onChange={(v) => setCfg({ filterMappings: v })}
            keyLabel="Question key"
            valueLabel="Required value"
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          onClick={submit}
          disabled={save.isPending || !form.programId || !form.kpiId || (needsValue && !form.valueQuestion)}
        >
          {save.isPending ? "Saving…" : indicator ? "Save changes" : "Add indicator"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
