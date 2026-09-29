"use client";

import * as React from "react";
import { MenuItem, Select, Stack } from "@mui/material";
import { COUNTRIES, DATE_RANGE_PRESETS } from "@/lib/mocks/fixtures";

/**
 * Presentational global filters shown in the top bar of every "view" page
 * (hidden entirely on admin pages). Wire this up to a shared filter context
 * or URL search params once pages need to react to the selection — kept as
 * local state here since the layout only owns the chrome, not page data.
 */
export function TopFilters() {
  const [country, setCountry] = React.useState(COUNTRIES[0]);
  const [range, setRange] = React.useState(DATE_RANGE_PRESETS[1]);

  return (
    <Stack direction="row" spacing={1.25}>
      <Select
        size="small"
        value={country}
        onChange={(e) => setCountry(e.target.value)}
        sx={{ minWidth: 150 }}
      >
        {COUNTRIES.map((c) => (
          <MenuItem key={c} value={c}>
            {c}
          </MenuItem>
        ))}
      </Select>
      <Select
        size="small"
        value={range}
        onChange={(e) => setRange(e.target.value)}
        sx={{ minWidth: 160 }}
      >
        {DATE_RANGE_PRESETS.map((r) => (
          <MenuItem key={r} value={r}>
            {r}
          </MenuItem>
        ))}
      </Select>
    </Stack>
  );
}
