"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Box,
  Button,
  Chip,
  IconButton,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import { OptionField, type KeyValueOption } from "./KeyValueEditor";
import { questionsForUnit, OWN_VALUE_MEASURES, unitPath } from "@/lib/framework/mapping";
import { AFRICA_COUNTRIES } from "@/lib/geo/africa";
import { NUMERIC_TYPES, type FormQuestion, type FormStructure } from "@/types/forms";
import {
  CLEANER_LABELS,
  COMMON_DIMENSIONS,
  MEASURE_LABELS,
  OPERATOR_LABELS,
  SCOPE_LABELS,
  type DistinctScope,
  type FieldCondition,
  type FilterCondition,
  type FilterOperator,
  type IdentityCleaner,
  type IdentityKey,
  type IndicatorMapping,
  type MappingDimension,
  type MeasureType,
  type OnMissingIdentity,
  type PeriodGrain,
} from "@/types/mapping";

const SUBMITTED: KeyValueOption = { value: "_submission_time", label: "When it was submitted" };
const option = (q: FormQuestion): KeyValueOption => ({
  value: q.path,
  label: [q.label, q.type].filter(Boolean).join(" · "),
});
const BAND = /^(\d+(?:\.\d+)?)\s*-\s*(\d+(?:\.\d+)?)\s*=\s*(.+)$/;
const isFieldCondition = (c: FilterCondition): c is FieldCondition => "field" in c;

/** "code=label" or "15-24=label" lines, edited as text and parsed when the field is left. */
function LinesField({
  label,
  help,
  initial,
  onCommit,
  valid,
}: {
  label: string;
  help: string;
  initial: string;
  onCommit: (lines: string[]) => void;
  /** Lines failing this are ignored, and said to be. */
  valid?: RegExp;
}) {
  const [text, setText] = React.useState(initial);
  const lines = (t: string) => t.split("\n").map((l) => l.trim()).filter(Boolean);
  const ignored = valid ? lines(text).filter((l) => !valid.test(l)) : [];
  return (
    <TextField
      size="small"
      multiline
      minRows={1}
      label={label}
      error={ignored.length > 0}
      helperText={ignored.length ? `Not understood, so ignored: ${ignored.join("; ")}` : help}
      value={text}
      onChange={(e) => {
        setText(e.target.value);
        onCommit(lines(e.target.value));
      }}
      sx={{ flex: 1 }}
    />
  );
}

function Section({ title, help, children }: { title: string; help?: string; children: React.ReactNode }) {
  return (
    <Stack spacing={1.25}>
      <Box>
        <Typography variant="subtitle2">{title}</Typography>
        {help && (
          <Typography variant="caption" color="text.secondary">
            {help}
          </Typography>
        )}
      </Box>
      {children}
    </Stack>
  );
}

const row = { direction: { xs: "column", sm: "row" } as const, spacing: 1, sx: { alignItems: { sm: "flex-start" } } };

/**
 * Edits a mapping document step by step: what counts, which records, how it is measured, when and
 * where, and how it is broken down. Without the form's structure the question paths are typed.
 */
export function MappingEditor({
  value,
  onChange,
  structure,
}: {
  value: IndicatorMapping;
  onChange: (mapping: IndicatorMapping) => void;
  structure?: FormStructure | null;
}) {
  const unit = unitPath(value);
  const readable = structure ? questionsForUnit(structure.questions, structure.groups, unit) : null;
  const questions = readable?.map(option);
  const repeats = structure?.groups.filter((g) => g.repeat) ?? [];
  // numeric measures read the unit's own answers; numbers first
  const ownQuestions = readable
    ?.filter((q) => !unit || !OWN_VALUE_MEASURES.includes(value.measure.type) || q.path.startsWith(`${unit}/`))
    .sort((a, b) => Number(!NUMERIC_TYPES.includes(a.type)) - Number(!NUMERIC_TYPES.includes(b.type)))
    .map(option);
  const dateOptions = readable
    ? [SUBMITTED, ...readable.filter((q) => ["date", "datetime", "today", "start"].includes(q.type)).map(option)]
    : undefined;
  const choicesOf = (path: string) =>
    structure?.questions
      .find((q) => q.path === path)
      ?.choices.map((c) => ({ value: c.name, label: c.label ?? c.name }));

  const { measure } = value;
  // names for the codes a select question stores (admin areas read "Kaduna", not "kaduna")
  const labelCount = Object.values(value.geography?.labels ?? {}).reduce((n, by) => n + Object.keys(by ?? {}).length, 0);
  const set = (patch: Partial<IndicatorMapping>) => onChange({ ...value, ...patch });
  function setPlace(level: "country" | "admin1" | "region", path: string) {
    const choices = structure?.questions.find((q) => q.path === path)?.choices ?? [];
    const renamed = Object.fromEntries(choices.filter((c) => c.label && c.label !== c.name).map((c) => [c.name, c.label!]));
    const labels = { ...value.geography?.labels };
    if (Object.keys(renamed).length) labels[level] = renamed;
    else delete labels[level];
    set({
      geography: { ...value.geography, [level]: path || undefined, labels: Object.keys(labels).length ? labels : undefined },
    });
  }
  const setMeasure = (patch: Partial<IndicatorMapping["measure"]>) => set({ measure: { ...measure, ...patch } });

  function changeMeasure(type: MeasureType) {
    const next: IndicatorMapping["measure"] = { type };
    if (type === "distinct_count") {
      next.scope = "year";
      next.onMissing = "exclude";
      next.identity = [{ fields: [{ field: "", clean: "id_or_phone" }] }];
    } else if (type !== "count") {
      next.field = measure.field;
    }
    set({ measure: next });
  }

  // ---- conditions: one all/any list here; nested and "any entry" conditions are kept as they are
  const mode = value.filters && "any" in value.filters ? "any" : "all";
  const conditions: FilterCondition[] = value.filters ? Object.values(value.filters)[0] : [];
  const setConditions = (next: FilterCondition[], nextMode: "all" | "any" = mode) =>
    set({ filters: next.length ? (nextMode === "all" ? { all: next } : { any: next }) : null });
  const setCondition = (i: number, patch: Partial<FieldCondition>) =>
    setConditions(conditions.map((c, j) => (j === i ? ({ ...c, ...patch } as FilterCondition) : c)));

  const identity: IdentityKey[] = measure.identity ?? [];
  const setIdentity = (next: IdentityKey[]) => setMeasure({ identity: next });
  const weakKey = identity.some((k) => k.fields.length === 1 && ["text", "phone"].includes(k.fields[0].clean));

  // ---- disaggregations; combinations default to each dimension alone
  const dimensions = value.dimensions ?? [];
  const names = dimensions.map((d) => d.name).filter(Boolean);
  const crosses = (value.combinations ?? []).filter((c) => c.length > 1);
  function setDimensions(next: MappingDimension[], nextCrosses: string[][] = crosses) {
    const defined = next.map((d) => d.name).filter(Boolean);
    const kept = nextCrosses.filter((c) => c.every((n) => defined.includes(n)));
    set({ dimensions: next, combinations: kept.length ? [...defined.map((n) => [n]), ...kept] : undefined });
  }
  const setDimension = (i: number, patch: Partial<MappingDimension>) => {
    const renamed = patch.name !== undefined ? dimensions[i].name : null;
    setDimensions(
      dimensions.map((d, j) => (j === i ? { ...d, ...patch } : d)),
      renamed === null ? crosses : crosses.map((c) => c.map((n) => (n === renamed ? (patch.name as string) : n))),
    );
  };

  return (
    <Stack spacing={2.5}>
      <Section title="1 · What counts">
        {structure ? (
          <TextField
            select
            size="small"
            label="Counted unit"
            value={value.unit.level === "repeat" ? value.unit.path : ""}
            onChange={(e) =>
              set({ unit: e.target.value ? { level: "repeat", path: e.target.value } : { level: "submission" } })
            }
            slotProps={{ select: { displayEmpty: true }, inputLabel: { shrink: true } }}
          >
            <MenuItem value="">Each whole submission</MenuItem>
            {repeats.map((g) => (
              <MenuItem key={g.path} value={g.path}>
                Each entry of “{g.label ?? g.name}” ({g.path})
              </MenuItem>
            ))}
            {unit && !repeats.some((g) => g.path === unit) && <MenuItem value={unit}>{unit} (not in the form)</MenuItem>}
          </TextField>
        ) : (
          <TextField
            size="small"
            label="Repeat path (empty: each whole submission)"
            value={unit ?? ""}
            onChange={(e) =>
              set({ unit: e.target.value ? { level: "repeat", path: e.target.value } : { level: "submission" } })
            }
          />
        )}
      </Section>

      <Section title="2 · Conditions" help="Only units meeting these are counted. A repeat entry can use its parents' answers.">
        {conditions.length > 1 && (
          <TextField
            select
            size="small"
            label="Count units meeting"
            value={mode}
            onChange={(e) => setConditions(conditions, e.target.value as "all" | "any")}
            sx={{ maxWidth: 240 }}
          >
            <MenuItem value="all">all conditions</MenuItem>
            <MenuItem value="any">any condition</MenuItem>
          </TextField>
        )}
        {conditions.map((c, i) => (
          <Stack key={`${conditions.length}-${i}`} {...row}>
            {isFieldCondition(c) ? (
              <>
                <OptionField label="Question" value={c.field} options={questions}
                  onChange={(field) => setCondition(i, { field })} />
                <TextField select size="small" label="Test" value={c.op} sx={{ minWidth: 160 }}
                  onChange={(e) => setCondition(i, { op: e.target.value as FilterOperator, value: undefined })}>
                  {Object.entries(OPERATOR_LABELS).map(([v, l]) => (
                    <MenuItem key={v} value={v}>{l}</MenuItem>
                  ))}
                </TextField>
                {c.op === "in" || c.op === "between" ? (
                  <LinesField
                    label={c.op === "in" ? "Answers" : "From, to"}
                    help="One per line"
                    initial={Array.isArray(c.value) ? c.value.join("\n") : ""}
                    onCommit={(lines) => setCondition(i, { value: lines })}
                  />
                ) : c.op !== "blank" && c.op !== "filled" ? (
                  <OptionField label="Answer" value={c.value == null ? "" : String(c.value)}
                    options={choicesOf(c.field)?.length ? choicesOf(c.field) : undefined}
                    onChange={(v) => setCondition(i, { value: v })} />
                ) : null}
              </>
            ) : (
              <Alert severity="info" sx={{ flex: 1 }}>
                Advanced condition (kept as saved; edit it through the API):{" "}
                <Box component="code" sx={{ wordBreak: "break-all" }}>{JSON.stringify(c)}</Box>
              </Alert>
            )}
            <IconButton size="small" aria-label="Remove condition"
              onClick={() => setConditions(conditions.filter((_, j) => j !== i))}>
              <CloseRoundedIcon fontSize="small" />
            </IconButton>
          </Stack>
        ))}
        <Button size="small" startIcon={<AddRoundedIcon />} sx={{ alignSelf: "flex-start" }}
          onClick={() => setConditions([...conditions, { field: "", op: "eq" }])}>
          Add condition
        </Button>
      </Section>

      <Section title="3 · Measure">
        <Stack {...row}>
          <TextField select size="small" label="Measure" value={measure.type} sx={{ minWidth: 200 }}
            onChange={(e) => changeMeasure(e.target.value as MeasureType)}>
            {Object.entries(MEASURE_LABELS).map(([v, l]) => (
              <MenuItem key={v} value={v}>{l}</MenuItem>
            ))}
          </TextField>
          {measure.type !== "count" && measure.type !== "distinct_count" && (
            <OptionField label="Value question" value={measure.field ?? ""} options={ownQuestions}
              onChange={(field) => setMeasure({ field })} />
          )}
          {measure.type === "weighted_average" && (
            <OptionField label="Weight question" value={measure.weightField ?? ""} options={ownQuestions}
              onChange={(weightField) => setMeasure({ weightField })} />
          )}
          {measure.type === "ratio" && (
            <OptionField label="Denominator question" value={measure.denominatorField ?? ""} options={ownQuestions}
              onChange={(denominatorField) => setMeasure({ denominatorField })} />
          )}
          {measure.type === "percentage" && (
            <LinesField label="Answers counted as yes" help="One per line; default yes, true, 1"
              initial={(measure.positiveValues ?? []).join("\n")}
              onCommit={(lines) => setMeasure({ positiveValues: lines.length ? lines : undefined })} />
          )}
        </Stack>

        {measure.type === "distinct_count" && (
          <Paper variant="outlined" sx={{ p: 1.5 }}>
            <Stack spacing={1.25}>
              <Stack {...row}>
                <TextField select size="small" label="Distinct within" value={measure.scope ?? "year"} sx={{ flex: 1 }}
                  onChange={(e) => setMeasure({ scope: e.target.value as DistinctScope })}>
                  {Object.entries(SCOPE_LABELS).map(([v, l]) => (
                    <MenuItem key={v} value={v}>{l}</MenuItem>
                  ))}
                </TextField>
                <TextField select size="small" label="Records with no identity" value={measure.onMissing ?? "exclude"}
                  sx={{ flex: 1 }} onChange={(e) => setMeasure({ onMissing: e.target.value as OnMissingIdentity })}>
                  <MenuItem value="exclude">Leave out (reported)</MenuItem>
                  <MenuItem value="count_each">Count each one</MenuItem>
                  <MenuItem value="fail">Stop this indicator</MenuItem>
                </TextField>
              </Stack>
              <Typography variant="caption" color="text.secondary">
                Each identity is counted once, in the period and place where it first appears, so later periods show newly
                counted ones. Keys are tried in order; the first with all its questions answered is used.
              </Typography>
              {identity.map((key, k) => (
                <Stack key={k} spacing={1}>
                  <Stack direction="row" sx={{ alignItems: "center", justifyContent: "space-between" }}>
                    <Typography variant="caption" sx={{ fontWeight: 600 }}>Key {k + 1}</Typography>
                    {identity.length > 1 && (
                      <IconButton size="small" aria-label="Remove key"
                        onClick={() => setIdentity(identity.filter((_, j) => j !== k))}>
                        <CloseRoundedIcon fontSize="small" />
                      </IconButton>
                    )}
                  </Stack>
                  {key.fields.map((f, n) => {
                    const setFields = (fields: IdentityKey["fields"]) =>
                      setIdentity(identity.map((other, j) => (j === k ? { fields } : other)));
                    return (
                      <Stack key={n} {...row}>
                        <OptionField label="Question" value={f.field} options={questions}
                          onChange={(field) => setFields(key.fields.map((x, m) => (m === n ? { ...x, field } : x)))} />
                        <TextField select size="small" label="Compare as" value={f.clean} sx={{ minWidth: 200 }}
                          onChange={(e) => setFields(key.fields.map((x, m) =>
                            m === n ? { ...x, clean: e.target.value as IdentityCleaner } : x))}>
                          {Object.entries(CLEANER_LABELS).map(([v, l]) => (
                            <MenuItem key={v} value={v}>{l}</MenuItem>
                          ))}
                        </TextField>
                        {key.fields.length > 1 && (
                          <IconButton size="small" aria-label="Remove question"
                            onClick={() => setFields(key.fields.filter((_, m) => m !== n))}>
                            <CloseRoundedIcon fontSize="small" />
                          </IconButton>
                        )}
                      </Stack>
                    );
                  })}
                  <Button size="small" sx={{ alignSelf: "flex-start" }}
                    onClick={() => setIdentity(identity.map((other, j) =>
                      j === k ? { fields: [...other.fields, { field: "", clean: "text" }] } : other))}>
                    And another question
                  </Button>
                </Stack>
              ))}
              <Button size="small" startIcon={<AddRoundedIcon />} sx={{ alignSelf: "flex-start" }}
                onClick={() => setIdentity([...identity, { fields: [{ field: "", clean: "phone" }] }])}>
                Add fallback key
              </Button>
              {weakKey && (
                <Alert severity="warning">
                  A name or phone number alone is a weak identity: people share names, and households share phones.
                  Combine them in one key.
                </Alert>
              )}
            </Stack>
          </Paper>
        )}
      </Section>

      <Section title="4 · Date and place" help="The region follows from the country unless a region question is given.">
        <Stack {...row}>
          <OptionField label="Date question" value={value.period?.date ?? "_submission_time"} options={dateOptions}
            onChange={(date) => set({ period: { ...value.period, date: date || "_submission_time" } })} />
          <TextField select size="small" label="Periods" value={value.period?.grain ?? "quarter"} sx={{ minWidth: 160 }}
            onChange={(e) => set({ period: { ...value.period, grain: e.target.value as PeriodGrain } })}>
            <MenuItem value="year">Years</MenuItem>
            <MenuItem value="quarter">Quarters</MenuItem>
            <MenuItem value="month">Months</MenuItem>
          </TextField>
        </Stack>
        <Stack {...row}>
          {(["country", "admin1", "region"] as const).map((level) => (
            <OptionField key={level} value={value.geography?.[level] ?? ""} options={questions}
              label={{ country: "Country question", admin1: "Admin 1 question", region: "Region question (optional)" }[level]}
              onChange={(path) => setPlace(level, path)} />
          ))}
        </Stack>
        <Autocomplete
          freeSolo
          size="small"
          options={AFRICA_COUNTRIES.map((c) => c.name)}
          value={value.geography?.defaultCountry ?? ""}
          onInputChange={(_, text) => set({ geography: { ...value.geography, defaultCountry: text || undefined } })}
          renderInput={(params) => (
            <TextField
              {...params}
              label="Country when the form has no country question"
              helperText="Optional. Otherwise the project's country is used, when it works in exactly one."
            />
          )}
        />
        {labelCount > 0 && (
          <Typography variant="caption" color="text.secondary">
            Area names come from the form&apos;s choices ({labelCount} stored code{labelCount === 1 ? "" : "s"} renamed,
            for example {Object.entries(Object.values(value.geography?.labels ?? {})[0] ?? {})[0]?.join(" → ")}).
          </Typography>
        )}
      </Section>

      <Section title="5 · Disaggregations"
        help="Use the same names across projects so their figures line up on the dashboards.">
        {dimensions.map((d, i) => (
          <Paper key={`${dimensions.length}-${i}`} variant="outlined" sx={{ p: 1.5 }}>
            <Stack spacing={1}>
              <Stack {...row}>
                <Autocomplete freeSolo size="small" options={COMMON_DIMENSIONS} inputValue={d.name} sx={{ flex: 1 }}
                  onInputChange={(_, name, reason) => reason !== "reset" && setDimension(i, { name })}
                  onChange={(_, name) => setDimension(i, { name: name ?? "" })}
                  renderInput={(params) => <TextField {...params} label="Name" />} />
                {d.fields && d.fields.length > 1 ? (
                  <TextField size="small" label="First filled of" value={d.fields.join(", ")} disabled sx={{ flex: 1 }} />
                ) : (
                  <OptionField label="Question" value={d.field ?? d.fields?.[0] ?? ""} options={questions}
                    onChange={(field) => {
                      const question = structure?.questions.find((q) => q.path === field);
                      setDimension(i, {
                        field,
                        fields: undefined,
                        multiple: question?.type === "select_multiple" ? "split" : "single",
                      });
                    }} />
                )}
                <IconButton size="small" aria-label="Remove disaggregation"
                  onClick={() => setDimensions(dimensions.filter((_, j) => j !== i))}>
                  <CloseRoundedIcon fontSize="small" />
                </IconButton>
              </Stack>
              <Stack {...row}>
                <TextField select size="small" label="Describes" value={d.type} sx={{ flex: 1 }}
                  onChange={(e) => setDimension(i, { type: e.target.value as "person" | "record" })}>
                  <MenuItem value="person">the person (e.g. sex)</MenuItem>
                  <MenuItem value="record">the record (e.g. training topic)</MenuItem>
                </TextField>
                <TextField select size="small" label="Blank answers" value={d.missing} sx={{ flex: 1 }}
                  onChange={(e) => setDimension(i, { missing: e.target.value as "unknown" | "omit" })}>
                  <MenuItem value="unknown">Show as “unknown”</MenuItem>
                  <MenuItem value="omit">Leave out of the breakdown</MenuItem>
                </TextField>
                <TextField select size="small" label="Multiple choices" value={d.multiple ?? "single"} sx={{ flex: 1 }}
                  onChange={(e) => setDimension(i, { multiple: e.target.value as "single" | "split" })}>
                  <MenuItem value="single">Keep the answer as one value</MenuItem>
                  <MenuItem value="split">Count under each choice</MenuItem>
                </TextField>
              </Stack>
              <Stack {...row}>
                <LinesField label="Rename values" help="code=label, one per line (optional)" valid={/^[^=]+=.+$/}
                  initial={Object.entries(d.values ?? {}).map(([k, v]) => `${k}=${v}`).join("\n")}
                  onCommit={(lines) => {
                    const pairs = lines.filter((l) => l.includes("=")).map((l) => {
                      const at = l.indexOf("=");
                      return [l.slice(0, at).trim(), l.slice(at + 1).trim()];
                    });
                    setDimension(i, { values: pairs.length ? Object.fromEntries(pairs) : undefined });
                  }} />
                <LinesField label="Number bands" help="15-24=youth, one per line (optional)" valid={BAND}
                  initial={(d.bands ?? []).map((b) => `${b.min}-${b.max}=${b.label}`).join("\n")}
                  onCommit={(lines) => {
                    const bands = lines.flatMap((l) => {
                      const m = l.match(BAND);
                      return m ? [{ min: Number(m[1]), max: Number(m[2]), label: m[3].trim() }] : [];
                    });
                    setDimension(i, { bands: bands.length ? bands : undefined });
                  }} />
              </Stack>
              {d.type === "record" && measure.type === "distinct_count" && (
                <Typography variant="caption" color="text.secondary">
                  One identity can count under several of these values, so they can add up to more than the total.
                </Typography>
              )}
            </Stack>
          </Paper>
        ))}
        <Button size="small" startIcon={<AddRoundedIcon />} sx={{ alignSelf: "flex-start" }}
          onClick={() => setDimensions([...dimensions, { name: "", field: "", type: "person", missing: "unknown" }])}>
          Add disaggregation
        </Button>
        {names.length > 1 && (
          <Autocomplete
            multiple
            size="small"
            options={combinationsOf(names)}
            value={crosses}
            getOptionLabel={(c) => c.join(" × ")}
            isOptionEqualToValue={(a, b) => [...a].sort().join() === [...b].sort().join()}
            onChange={(_, next) => setDimensions(dimensions, next)}
            renderValue={(items, getItemProps) =>
              items.map((item, index) => {
                const { key, ...rest } = getItemProps({ index });
                return <Chip key={key} size="small" label={item.join(" × ")} {...rest} />;
              })
            }
            renderInput={(params) => (
              <TextField {...params} label="Combinations"
                helperText="Each disaggregation is always reported alone; add the crosses the dashboards filter by." />
            )}
          />
        )}
      </Section>
    </Stack>
  );
}

/** The two- and three-way crosses of the dimensions. */
function combinationsOf(names: string[]): string[][] {
  const out: string[][] = [];
  names.forEach((a, i) =>
    names.slice(i + 1).forEach((b, j) => {
      out.push([a, b]);
      names.slice(i + j + 2).forEach((c) => out.push([a, b, c]));
    }),
  );
  return out;
}
