"use client";

import { Box, LinearProgress, MenuItem, Stack, TextField, Typography } from "@mui/material";
import { entityRows, useEntityTree } from "@/lib/iam/queries";

/** "USD 12,500" (no decimals for whole amounts); "—" when unknown. */
export function money(value: number | null | undefined, currency?: string | null): string {
  if (value == null) return "—";
  const amount = value.toLocaleString(undefined, { maximumFractionDigits: 2 });
  return currency ? `${currency} ${amount}` : amount;
}

export function pct(value: number | null | undefined, digits = 0): string {
  return value == null ? "—" : `${value.toFixed(digits)}%`;
}

/** Progress bar with its % beside it; colour follows how far along it is. */
export function ProgressBar({ value, width = 140 }: { value: number | null | undefined; width?: number | string }) {
  const v = Math.max(0, Math.min(100, value ?? 0));
  return (
    <Stack direction="row" spacing={1} sx={{ alignItems: "center", minWidth: width }}>
      <Box sx={{ flex: 1 }}>
        <LinearProgress
          variant="determinate"
          value={v}
          color={v >= 100 ? "success" : "primary"}
          sx={{ height: 6, borderRadius: 3 }}
        />
      </Box>
      <Typography variant="caption" className="tabular-nums" sx={{ minWidth: 34, textAlign: "right" }}>
        {pct(value)}
      </Typography>
    </Stack>
  );
}

/**
 * Owning entity (tenant) picker. Empty means "my entity" (the backend default). Hidden
 * when the caller can't list entities (no tenants:view), since the default then applies.
 */
export function OwnerEntityField({
  value,
  onChange,
  helperText = "Its users (and their parent entities') see this. Defaults to your entity.",
}: {
  value?: string | null;
  onChange: (entityId: string | null) => void;
  helperText?: string;
}) {
  const rows = useEntityTree({ select: entityRows });
  if (rows.isError) return null;
  return (
    <TextField
      select
      label="Owner entity"
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value || null)}
      helperText={helperText}
      fullWidth
    >
      <MenuItem value="">
        <em>My entity</em>
      </MenuItem>
      {(rows.data ?? []).map(({ entity, depth }) => (
        <MenuItem key={entity.id} value={entity.id} sx={{ pl: 2 + depth * 2 }}>
          {entity.name}
        </MenuItem>
      ))}
    </TextField>
  );
}
