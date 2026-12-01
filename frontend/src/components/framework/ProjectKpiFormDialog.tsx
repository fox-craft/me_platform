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
  FormControlLabel,
  FormHelperText,
  MenuItem,
  Stack,
  Switch,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { DisaggregationFields } from "./DisaggregationFields";
import { MappingEditor } from "./MappingEditor";
import { mappingProblems, newMapping } from "@/lib/framework/mapping";
import { IndicatorTargets } from "./IndicatorTargets";
import { OptionField, type KeyValueOption } from "./KeyValueEditor";
import { useFormStructure, useProjectForms } from "@/lib/forms/queries";
import { NUMERIC_TYPES, type FormQuestion } from "@/types/forms";
import {
  useKpiOptions,
  useProgramKpis,
  useProgramOptions,
  useProject,
  useProjectKpis,
  useSaveProjectKpi,
} from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import {
  AGGREGATION_LABELS,
  COUNT_BASED,
  type AggregationMethod,
  type DisaggregatorConfig,
  type Kpi,
  type ProjectKpi,
  type ProjectKpiRequest,
  type Ref,
} from "@/types/framework";

const questionOption = (q: FormQuestion): KeyValueOption => ({
  value: q.path,
  label: [q.label, q.type].filter(Boolean).join(" · "),
});

/** The KPI's institution-level disaggregation, read-only, as an indicator that inherits it uses it. */
function InheritedConfig({ config }: { config?: DisaggregatorConfig | null }) {
  const rows: [string, string[]][] = [
    ["Disaggregations", Object.entries(config?.disaggregatorMappings ?? {}).map(([k, v]) => `${k} → ${v}`)],
    ["Admin areas", Object.entries(config?.adminMappings ?? {}).filter(([, v]) => v).map(([k, v]) => `${k} → ${v}`)],
    ["Filters", Object.entries(config?.filterMappings ?? {}).map(([k, v]) => `${k} = ${v}`)],
  ];
  if (rows.every(([, items]) => items.length === 0)) {
    return <Alert severity="info">The KPI has no default disaggregation yet: totals only.</Alert>;
  }
  return (
    <Stack spacing={1}>
      {rows
        .filter(([, items]) => items.length)
        .map(([label, items]) => (
          <Stack key={label} direction="row" sx={{ alignItems: "center", gap: 1, flexWrap: "wrap" }}>
            <Typography variant="body2" color="text.secondary" sx={{ minWidth: 120 }}>
              {label}
            </Typography>
            {items.map((item) => (
              <Chip key={item} size="small" variant="outlined" label={item} sx={{ fontFamily: "monospace" }} />
            ))}
          </Stack>
        ))}
    </Stack>
  );
}

/**
 * A project indicator: a KPI the project reports under one of its programs, and where its data
 * comes from, picked step by step from the project's linked forms (read live from the
 * FormBuilder): the form → the survey section (block) holding the KPI's questions → the value
 * question → disaggregations, admin areas and filters, from the form's questions and choices.
 */
export function ProjectKpiFormDialog({
  projectId,
  indicator,
  canMap = true,
  onClose,
}: {
  projectId: string;
  indicator: ProjectKpi | null;
  /** Whether the caller may change the data source mapping; without it only the targets are managed. */
  canMap?: boolean;
  onClose: () => void;
}) {
  const save = useSaveProjectKpi();
  const allPrograms = useProgramOptions();
  // a project sits under the programs it was put in and those its indicators report to; a new indicator
  // joins them, so with a single program it is filled in and fixed, with several the choice is limited to them
  const existing = useProjectKpis(projectId);
  const project = useProject(projectId);
  const projectProgramIds = [
    ...new Set([...(project.data?.programIds ?? []), ...(existing.data ?? []).map((k) => k.program.id)]),
  ];
  const linkedKpiIds = new Set((existing.data ?? []).map((k) => k.kpi.id));
  const programOptions = (allPrograms.data ?? []).filter(
    (p) => !!indicator || projectProgramIds.length === 0 || projectProgramIds.includes(p.id),
  );
  const lockedProgram = !indicator && programOptions.length === 1 && projectProgramIds.length === 1;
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
    // new indicators inherit the KPI's disaggregation; the indicator's own config is kept while it does
    inheritDisaggregatorConfig: indicator?.inheritDisaggregatorConfig ?? true,
    disaggregatorConfig: {
      disaggregatorMappings: cfg?.disaggregatorMappings ?? {},
      aggregateMethod: cfg?.aggregateMethod ?? null,
      adminMappings: cfg?.adminMappings ?? {},
      filterMappings: cfg?.filterMappings ?? {},
    },
    // new indicators use mapping rules; existing block mappings stay as they are until switched
    mapping: indicator ? (indicator.mapping ?? null) : newMapping(),
  }));
  const mapped = !!form.mapping;
  const inherit = form.inheritDisaggregatorConfig !== false;
  const programId = lockedProgram ? programOptions[0].id : form.programId;
  const set = <K extends keyof ProjectKpiRequest>(key: K, value: ProjectKpiRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));
  const setCfg = (patch: Partial<NonNullable<ProjectKpiRequest["disaggregatorConfig"]>>) =>
    setForm((f) => ({
      ...f,
      disaggregatorConfig: { ...f.disaggregatorConfig, ...patch },
    }));

  // the question naming the KPI a submission reports on, and its answer for this KPI (default: the KPI's code)
  const dsc = form.dataSourceConfig ?? {};
  const setDsc = (key: string, value: string) =>
    setForm((f) => {
      const next = { ...(f.dataSourceConfig ?? {}) };
      if (value) next[key] = value;
      else delete next[key];
      return { ...f, dataSourceConfig: Object.keys(next).length ? next : null };
    });

  // only KPIs linked to the chosen program can be reported under it
  const programKpis = useProgramKpis(programId || undefined, {
    select: (links) => links.map((l) => l.kpi),
  });
  // the KPI's own aggregation method and institution-level disaggregation, from the cached KPI list
  const kpisById = useKpiOptions({
    select: (kpis: Kpi[]) => Object.fromEntries(kpis.map((k) => [k.id, k])) as Record<string, Kpi>,
  });
  const kpiMethod = kpisById.data?.[form.kpiId]?.aggregationMethod;
  const inheritedConfig = kpisById.data?.[form.kpiId]?.disaggregatorConfig;
  const method: AggregationMethod | undefined =
    (inherit ? null : form.disaggregatorConfig?.aggregateMethod) ?? kpiMethod;
  const countBased = !!method && COUNT_BASED.includes(method);
  const needsValue = !mapped && !!form.blockKey && !!method && !countBased;
  const problems = form.mapping ? mappingProblems(form.mapping, kpiMethod) : [];
  if (form.mapping && !form.assetUid) problems.unshift("Pick the form.");

  function submit() {
    const body: ProjectKpiRequest = {
      ...form,
      programId,
      assetUid: form.assetUid || null,
      blockKey: form.mapping ? null : form.blockKey || null,
      valueQuestion: form.mapping || countBased ? null : form.valueQuestion || null,
      // a mapping carries its own disaggregations
      inheritDisaggregatorConfig: form.mapping ? false : form.inheritDisaggregatorConfig,
    };
    save.mutate({ id: indicator?.id, body }, { onSuccess: onClose });
  }

  // a KPI the project already reports can be picked again: another source, combined with the first
  const kpiOptions: Ref[] = programKpis.data ?? [];
  const addingSource = !indicator && linkedKpiIds.has(form.kpiId);
  const kpiCode = indicator?.kpi.code ?? kpiOptions.find((k) => k.id === form.kpiId)?.code ?? "";

  // the data source, from the project's forms and the chosen form's structure
  const projectForms = useProjectForms(projectId);
  const linkedForms = projectForms.data ?? [];
  const formLinked = !!form.assetUid && linkedForms.some((f) => f.assetUid === form.assetUid);
  const structure = useFormStructure(formLinked ? form.assetUid : null);
  const groups = structure.data?.groups ?? [];
  const questions = structure.data?.questions ?? [];
  // any question of the form can hold the value: the section's first, numbers before the rest
  const rank = (q: FormQuestion) =>
    (!!form.blockKey && q.groups.includes(form.blockKey) ? 0 : 2) + (NUMERIC_TYPES.includes(q.type) ? 0 : 1);
  const valueOptions = [...questions].sort((a, b) => rank(a) - rank(b)).map(questionOption);
  const formTitle =
    linkedForms.find((f) => f.assetUid === form.assetUid)?.name ?? structure.data?.name ?? form.assetUid ?? "";
  const allQuestions = questions.map(questionOption);
  const selectQuestions = questions.filter((q) => q.type.startsWith("select")).map(questionOption);
  const choicesOf = (key: string): KeyValueOption[] =>
    (questions.find((q) => q.path === key || q.name === key)?.choices ?? []).map((c) => ({
      value: c.name,
      label: c.label ?? c.name,
    }));
  const structured = !!structure.data;

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="md" fullWidth scroll="paper">
      <DialogTitle>
        {indicator ? `${canMap ? "Edit" : "View"} indicator ${indicator.kpi.code}` : "Add indicator"}
      </DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2.5}>
          <Box component="fieldset" disabled={!canMap} sx={{ border: 0, p: 0, m: 0, minWidth: 0 }}>
            <Stack spacing={2.5}>
              {!canMap && (
                <Alert severity="info">
                  You can view this indicator&apos;s data source; only its targets and baselines can be changed by you.
                </Alert>
              )}
              {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                <TextField
                  select
                  label="Program"
                  value={programId}
                  disabled={lockedProgram}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      programId: e.target.value,
                      kpiId: "",
                    }))
                  }
                  required
                  fullWidth
                >
                  {programOptions.map((p) => (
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
                  disabled={!programId}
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

              {addingSource && (
                <Alert severity="info">
                  The project already reports this KPI. This adds another source: the pipeline combines them before
                  counting, so both need mapping rules with the same measure and disaggregations.
                </Alert>
              )}
              <Divider />
              <Stack direction={{ xs: "column", sm: "row" }} spacing={1}
                sx={{ alignItems: { sm: "center" }, justifyContent: "space-between" }}>
                <Typography variant="subtitle2">Data source (FormBuilder)</Typography>
                <ToggleButtonGroup
                  size="small"
                  exclusive
                  value={mapped ? "rules" : "block"}
                  onChange={(_, v) => v && set("mapping", v === "rules" ? (indicator?.mapping ?? newMapping()) : null)}
                >
                  <ToggleButton value="rules">Mapping rules</ToggleButton>
                  <ToggleButton value="block">Single block</ToggleButton>
                </ToggleButtonGroup>
              </Stack>
              {projectForms.data && linkedForms.length === 0 && (
                <Alert severity="info">
                  Link the project&apos;s form under Forms on this page first; then map this indicator to one of its
                  sections.
                </Alert>
              )}
              {structure.error && (
                <Alert severity="warning">
                  Couldn&apos;t read the form from the FormBuilder ({errorMessage(structure.error)}); the keys below can
                  still be typed.
                </Alert>
              )}
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                <TextField
                  select
                  label="Form"
                  value={form.assetUid ?? ""}
                  onChange={(e) =>
                    setForm((f) => ({
                      ...f,
                      assetUid: e.target.value,
                      blockKey: "",
                      valueQuestion: "",
                      // question paths belong to the form: start the rules again for another one
                      mapping: f.mapping ? newMapping() : null,
                    }))
                  }
                  helperText="One of the project's linked forms."
                  fullWidth
                >
                  <MenuItem value="">
                    <em>None</em>
                  </MenuItem>
                  {linkedForms.map((f) => (
                    <MenuItem key={f.id} value={f.assetUid}>
                      {f.name}
                    </MenuItem>
                  ))}
                  {!!form.assetUid && !formLinked && (
                    <MenuItem value={form.assetUid}>{form.assetUid} (not linked to this project)</MenuItem>
                  )}
                </TextField>
                {!mapped && (
                  <>
                {structured ? (
                  <TextField
                    select
                    label="Section (block)"
                    value={form.blockKey ?? ""}
                    onChange={(e) =>
                      setForm((f) => ({
                        ...f,
                        blockKey: e.target.value,
                        valueQuestion: "",
                      }))
                    }
                    helperText="The survey group holding this KPI's questions; a repeat counts once per entry."
                    fullWidth
                  >
                    <MenuItem value="">
                      <em>None</em>
                    </MenuItem>
                    {groups.map((g) => (
                      <MenuItem key={g.path} value={g.name}>
                        <Stack>
                          <Typography variant="body2">
                            {g.label ?? g.name}
                            {g.repeat ? " · repeat" : ""}
                          </Typography>
                          <Typography variant="caption" color="text.secondary" sx={{ fontFamily: "monospace" }}>
                            {g.path}
                          </Typography>
                        </Stack>
                      </MenuItem>
                    ))}
                    {!!form.blockKey && !groups.some((g) => g.name === form.blockKey) && (
                      <MenuItem value={form.blockKey}>{form.blockKey} (not in the form)</MenuItem>
                    )}
                  </TextField>
                ) : (
                  <TextField
                    label="Selected form"
                    value={form.assetUid ? formTitle : ""}
                    placeholder="Pick a form"
                    helperText={
                      structure.isLoading
                        ? "Reading the form's sections…"
                        : "The form's sections load once it is picked."
                    }
                    slotProps={{ input: { readOnly: true } }}
                    fullWidth
                  />
                )}
                  </>
                )}
              </Stack>
              {form.mapping ? (
                <>
                  <MappingEditor
                    key={form.assetUid ?? ""}
                    value={form.mapping}
                    onChange={(m) => set("mapping", m)}
                    structure={structure.data}
                  />
                  {problems.length > 0 && (
                    <Alert severity="warning">
                      {problems.map((p) => (
                        <div key={p}>{p}</div>
                      ))}
                    </Alert>
                  )}
                </>
              ) : (
                <>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                <Stack sx={{ flex: 1, minWidth: 0 }}>
                  <OptionField
                    fullWidth
                    label="KPI question key"
                    value={(dsc.kpiQuestion as string | undefined) ?? "kpi"}
                    options={structured ? allQuestions : undefined}
                    onChange={(v) => setDsc("kpiQuestion", v === "kpi" ? "" : v)}
                  />
                  <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, mx: 1.75 }}>
                    The question whose answer says which KPI a submission reports on (default kpi).
                  </Typography>
                </Stack>
                <TextField
                  size="small"
                  label="KPI question value"
                  sx={{ flex: 1, minWidth: 0 }}
                  value={(dsc.kpiValue as string | undefined) ?? kpiCode}
                  onChange={(e) => setDsc("kpiValue", e.target.value === kpiCode ? "" : e.target.value)}
                  helperText="Defaults to the KPI code; type to override."
                />
              </Stack>
              <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                <TextField
                  select
                  label="Aggregation"
                  sx={{ flex: 1, minWidth: 0 }}
                  value={inherit ? "" : (form.disaggregatorConfig?.aggregateMethod ?? "")}
                  disabled={inherit}
                  onChange={(e) =>
                    setCfg({
                      aggregateMethod: (e.target.value || null) as AggregationMethod | null,
                    })
                  }
                  helperText={
                    kpiMethod
                      ? `The KPI's default is ${AGGREGATION_LABELS[kpiMethod]}.`
                      : "Overrides the KPI's method for this project."
                  }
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
                {countBased ? (
                  <TextField
                    label="Value question"
                    value=""
                    disabled
                    helperText="Not used: count based methods count submissions."
                    sx={{ flex: 1, minWidth: 0 }}
                  />
                ) : (
                  <Stack sx={{ flex: 1, minWidth: 0 }}>
                    <OptionField
                      fullWidth
                      label={needsValue ? "Value question *" : "Value question"}
                      value={form.valueQuestion ?? ""}
                      options={structured ? valueOptions : undefined}
                      onChange={(v) => set("valueQuestion", v)}
                    />
                    <Typography
                      variant="caption"
                      color={needsValue && !form.valueQuestion ? "error" : "text.secondary"}
                      sx={{ mt: 0.5, mx: 1.75 }}
                    >
                      {structured
                        ? "The question holding the value: the section's first, numbers before the rest."
                        : "The question holding the value."}
                    </Typography>
                  </Stack>
                )}
              </Stack>
              <Box>
                <FormControlLabel
                  control={
                    <Switch
                      checked={inherit}
                      onChange={(e) => set("inheritDisaggregatorConfig", e.target.checked)}
                    />
                  }
                  label="Inherit the KPI's disaggregation"
                />
                <FormHelperText sx={{ mt: -0.5, ml: 6 }}>
                  {inherit
                    ? "Uses the disaggregations, admin areas and filters set on the KPI (Admin → Framework → KPIs). Turn off to define this indicator's own."
                    : "This indicator's own disaggregations, admin areas and filters are used."}
                </FormHelperText>
              </Box>
              {inherit ? (
                <InheritedConfig config={inheritedConfig} />
              ) : (
                <DisaggregationFields
                  value={form.disaggregatorConfig}
                  onChange={setCfg}
                  disaggregateOptions={structured ? (selectQuestions.length ? selectQuestions : allQuestions) : undefined}
                  questionOptions={structured ? allQuestions : undefined}
                  choicesOf={structured ? choicesOf : undefined}
                />
              )}
                </>
              )}
            </Stack>
          </Box>
          {indicator ? (
            <>
              <Divider />
              <IndicatorTargets indicator={indicator} />
            </>
          ) : (
            <Alert severity="info">Save the indicator first; then add its targets and baselines here.</Alert>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          {canMap ? "Cancel" : "Close"}
        </Button>
        {canMap && (
          <Button
            variant="contained"
            onClick={submit}
            disabled={
              save.isPending || !programId || !form.kpiId || problems.length > 0 || (needsValue && !form.valueQuestion)
            }
          >
            {save.isPending ? "Saving…" : indicator ? "Save changes" : "Add indicator"}
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
}
