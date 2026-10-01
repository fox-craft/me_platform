"use client";

import * as React from "react";
import { Autocomplete, Checkbox, Chip, Stack, TextField, Typography } from "@mui/material";

export interface SelectOption {
  value: string | number;
  label: string;
  /** heading the option is listed under */
  group?: string;
}

/**
 * A multi-select: the selector, and under it what is picked as chips, each removable. Picked
 * values stay listed (and removable) even when the choices no longer include them.
 */
export function MultiSelectField({
  label,
  options,
  value,
  onChange,
  loading = false,
  disabled = false,
  helperText,
  emptyPlaceholder = "All",
  labelOf = String,
  icon,
}: {
  label: string;
  options: SelectOption[];
  value: (string | number)[];
  onChange: (value: (string | number)[]) => void;
  loading?: boolean;
  disabled?: boolean;
  helperText?: string;
  /** shown in the selector while nothing is picked */
  emptyPlaceholder?: string;
  /** the label of a picked value that isn't among the options */
  labelOf?: (value: string | number) => string;
  /** e.g. a flag, shown before an option and in its chip */
  icon?: (option: SelectOption) => React.ReactElement | null;
}) {
  const selected: SelectOption[] = value.map(
    (v) => options.find((o) => o.value === v) ?? { value: v, label: labelOf(v) },
  );
  const grouped = options.some((o) => o.group);

  return (
    <Stack spacing={1}>
      <Autocomplete
        multiple
        size="small"
        disableCloseOnSelect
        disabled={disabled}
        options={options}
        value={selected}
        loading={loading}
        onChange={(_, picked) => onChange(picked.map((o) => o.value))}
        isOptionEqualToValue={(a, b) => a.value === b.value}
        getOptionLabel={(o) => o.label}
        groupBy={grouped ? (o) => o.group ?? "" : undefined}
        // the picked values are listed below the selector, not inside it
        renderValue={() => null}
        noOptionsText={loading ? "Loading…" : "Nothing to choose from"}
        renderOption={({ key, ...props }, option, { selected: checked }) => (
          <li key={key} {...props}>
            <Checkbox size="small" checked={checked} sx={{ p: 0.5, mr: 1 }} />
            <Stack direction="row" spacing={1} sx={{ alignItems: "center", minWidth: 0 }}>
              {icon?.(option)}
              <Typography variant="body2">{option.label}</Typography>
            </Stack>
          </li>
        )}
        renderInput={(params) => (
          <TextField
            {...params}
            label={label}
            helperText={helperText}
            placeholder={value.length ? `${value.length} selected` : emptyPlaceholder}
            // keep Autocomplete's own slot props (they carry the input ref) and only pin the label
            slotProps={{ ...params.slotProps, inputLabel: { ...params.slotProps.inputLabel, shrink: true } }}
          />
        )}
      />
      {selected.length > 0 && (
        <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
          {selected.map((o) => (
            <Chip
              key={o.value}
              size="small"
              icon={icon?.(o) ?? undefined}
              label={o.label}
              onDelete={() => onChange(value.filter((v) => v !== o.value))}
              sx={{ maxWidth: "100%", "& .MuiChip-icon": { ml: 1 } }}
            />
          ))}
        </Stack>
      )}
    </Stack>
  );
}
