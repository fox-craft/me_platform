"use client";

import { Autocomplete, Button, IconButton, Stack, TextField, Typography } from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";

/** A choice for a key or value: what is stored, and how it reads. */
export interface KeyValueOption {
  value: string;
  label: string;
}

/**
 * Edits a string → string map as rows. `fixedKeys` shows exactly those keys (values only);
 * otherwise rows can be added and removed. With `keyOptions` / `valueOptions` a field picks
 * from a list (e.g. the survey's questions, or a question's choices) and still accepts typing.
 */
export function KeyValueEditor({
  label,
  help,
  value,
  onChange,
  keyLabel = "Name",
  valueLabel = "Question key",
  fixedKeys,
  keyOptions,
  valueOptions,
}: {
  label: string;
  help?: string;
  value: Record<string, string>;
  onChange: (value: Record<string, string>) => void;
  keyLabel?: string;
  valueLabel?: string;
  fixedKeys?: string[];
  keyOptions?: KeyValueOption[];
  /** The options for a row's value; a function gets the row's key (e.g. a question → its choices). */
  valueOptions?: KeyValueOption[] | ((key: string) => KeyValueOption[]);
}) {
  const rows: [string, string][] = fixedKeys ? fixedKeys.map((k) => [k, value[k] ?? ""]) : Object.entries(value);

  function update(index: number, key: string, val: string) {
    const next = [...rows];
    next[index] = [key, val];
    onChange(Object.fromEntries(next.filter(([k, v]) => k !== "" || v !== "")));
  }

  return (
    <Stack spacing={1}>
      <Typography variant="subtitle2">{label}</Typography>
      {help && (
        <Typography variant="caption" color="text.secondary" sx={{ mt: "-4px !important" }}>
          {help}
        </Typography>
      )}
      {rows.map(([k, v], i) => {
        const options = typeof valueOptions === "function" ? valueOptions(k) : valueOptions;
        return (
          <Stack key={fixedKeys ? k : i} direction="row" spacing={1} sx={{ alignItems: "center" }}>
            <OptionField
              label={keyLabel}
              value={k}
              options={keyOptions}
              onChange={(next) => update(i, next, v)}
              disabled={!!fixedKeys}
            />
            <OptionField label={valueLabel} value={v} options={options} onChange={(next) => update(i, k, next)} />
            {!fixedKeys && (
              <IconButton size="small" onClick={() => onChange(Object.fromEntries(rows.filter((_, j) => j !== i)))}>
                <CloseRoundedIcon fontSize="small" />
              </IconButton>
            )}
          </Stack>
        );
      })}
      {!fixedKeys && (
        <Button
          size="small"
          startIcon={<AddRoundedIcon />}
          onClick={() => onChange({ ...value, [`new_${rows.length + 1}`]: "" })}
          sx={{ alignSelf: "flex-start" }}
        >
          Add
        </Button>
      )}
    </Stack>
  );
}

/** A text field, or a picker over options that still accepts typed values (`label` is the field's). */
export function OptionField({
  label,
  value,
  options,
  onChange,
  disabled,
  fullWidth = false,
}: {
  label: string;
  value: string;
  options?: KeyValueOption[];
  onChange: (value: string) => void;
  disabled?: boolean;
  /** Take the container's width (in a column) instead of sharing a row. */
  fullWidth?: boolean;
}) {
  const sx = fullWidth ? { width: "100%" } : { flex: 1 };
  if (!options || disabled) {
    return (
      <TextField size="small" label={label} value={value} onChange={(e) => onChange(e.target.value)} disabled={disabled}
        sx={sx} />
    );
  }
  const byValue = new Map(options.map((o) => [o.value, o]));
  return (
    <Autocomplete
      freeSolo
      size="small"
      options={options}
      value={byValue.get(value) ?? value}
      onChange={(_, next) => onChange(typeof next === "string" ? next : (next?.value ?? ""))}
      onInputChange={(_, text, reason) => {
        if (reason === "input" && !byValue.has(text)) onChange(text);
      }}
      getOptionLabel={(o) => (typeof o === "string" ? o : o.value)}
      renderOption={(props, o) => {
        const { key, ...rest } = props;
        return (
          <li key={key} {...rest}>
            <Stack sx={{ minWidth: 0 }}>
              <Typography variant="body2" sx={{ fontFamily: "monospace" }} noWrap>{o.value}</Typography>
              {o.label !== o.value && (
                <Typography variant="caption" color="text.secondary" noWrap>{o.label}</Typography>
              )}
            </Stack>
          </li>
        );
      }}
      isOptionEqualToValue={(a, b) => (typeof b === "string" ? a.value === b : a.value === b.value)}
      renderInput={(params) => <TextField {...params} label={label} />}
      sx={sx}
    />
  );
}
