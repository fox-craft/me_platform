"use client";

import * as React from "react";
import { Autocomplete, InputAdornment, Stack, TextField, Typography } from "@mui/material";
import { CountryFlag } from "./CountryFlag";
import { AFRICA_COUNTRIES } from "@/lib/geo/africa";

const OPTIONS = [...AFRICA_COUNTRIES].sort((a, b) => a.region.localeCompare(b.region) || a.name.localeCompare(b.name));

/**
 * A single country from the same list as the cascading admin-area selectors, grouped by region
 * and shown with its flag. With `freeSolo` other text is kept too (e.g. "Global", "West Africa").
 */
export function CountrySelect({
  label = "Country",
  value,
  onChange,
  freeSolo = false,
  helperText,
}: {
  label?: string;
  /** country name */
  value: string;
  onChange: (country: string) => void;
  freeSolo?: boolean;
  helperText?: string;
}) {
  return (
    <Autocomplete
      fullWidth
      freeSolo={freeSolo}
      autoSelect={freeSolo}
      options={OPTIONS.map((c) => c.name)}
      groupBy={(name) => OPTIONS.find((c) => c.name === name)?.region ?? ""}
      value={value || null}
      onChange={(_, picked) => onChange(picked ?? "")}
      renderOption={({ key, ...props }, name) => (
        <li key={key} {...props}>
          <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
            <CountryFlag country={name} />
            <Typography variant="body2">{name}</Typography>
          </Stack>
        </li>
      )}
      renderInput={(params) => (
        <TextField
          {...params}
          label={label}
          helperText={helperText}
          slotProps={{
            ...params.slotProps,
            input: {
              ...params.slotProps.input,
              startAdornment: (
                <>
                  <InputAdornment position="start" sx={{ mr: 0, ml: 0.5 }}>
                    <CountryFlag country={value} />
                  </InputAdornment>
                  {params.slotProps.input.startAdornment}
                </>
              ),
            },
          }}
        />
      )}
    />
  );
}
