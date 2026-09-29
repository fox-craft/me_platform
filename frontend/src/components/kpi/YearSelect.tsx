"use client";

import { MenuItem, TextField } from "@mui/material";

/** "Latest" (each KPI's latest year with data) or one year. */
export function YearSelect({
  years,
  value,
  onChange,
}: {
  years: number[];
  value: number | null;
  onChange: (year: number | null) => void;
}) {
  return (
    <TextField
      select
      size="small"
      label="Year"
      value={value ?? ""}
      onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
      sx={{ minWidth: 130 }}
    >
      <MenuItem value="">Latest</MenuItem>
      {years.map((y) => (
        <MenuItem key={y} value={y}>
          {y}
        </MenuItem>
      ))}
    </TextField>
  );
}
