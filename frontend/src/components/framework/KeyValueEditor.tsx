"use client";

import { Button, IconButton, Stack, TextField, Typography } from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";

/**
 * Edits a string → string map as rows. `fixedKeys` shows exactly those keys (values only);
 * otherwise rows can be added and removed.
 */
export function KeyValueEditor({
  label,
  help,
  value,
  onChange,
  keyLabel = "Name",
  valueLabel = "Question key",
  fixedKeys,
}: {
  label: string;
  help?: string;
  value: Record<string, string>;
  onChange: (value: Record<string, string>) => void;
  keyLabel?: string;
  valueLabel?: string;
  fixedKeys?: string[];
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
      {rows.map(([k, v], i) => (
        <Stack key={fixedKeys ? k : i} direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <TextField
            size="small"
            label={keyLabel}
            value={k}
            onChange={(e) => update(i, e.target.value, v)}
            disabled={!!fixedKeys}
            sx={{ flex: 1 }}
          />
          <TextField
            size="small"
            label={valueLabel}
            value={v}
            onChange={(e) => update(i, k, e.target.value)}
            sx={{ flex: 1 }}
          />
          {!fixedKeys && (
            <IconButton size="small" onClick={() => onChange(Object.fromEntries(rows.filter((_, j) => j !== i)))}>
              <CloseRoundedIcon fontSize="small" />
            </IconButton>
          )}
        </Stack>
      ))}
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
