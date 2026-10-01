"use client";

import * as React from "react";
import { Box, Stack, Typography } from "@mui/material";
import {
  AO,
  BF,
  BI,
  BJ,
  BW,
  CD,
  CF,
  CG,
  CI,
  CM,
  CV,
  DJ,
  DZ,
  EG,
  ER,
  ET,
  GA,
  GH,
  GM,
  GN,
  GQ,
  GW,
  KE,
  KM,
  LR,
  LS,
  LY,
  MA,
  MG,
  ML,
  MR,
  MU,
  MW,
  MZ,
  NA,
  NE,
  NG,
  RW,
  SC,
  SD,
  SL,
  SN,
  SO,
  SS,
  ST,
  SZ,
  TD,
  TG,
  TN,
  TZ,
  UG,
  ZA,
  ZM,
  ZW,
  type FlagComponent,
} from "country-flag-icons/react/3x2";
import { findCountry } from "@/lib/geo/africa";

/** The African flags only, so the rest of the set stays out of the bundle. */
const FLAGS: Record<string, FlagComponent> = { AO, BF, BI, BJ, BW, CD, CF, CG, CI, CM, CV, DJ, DZ, EG, ER, ET, GA, GH, GM, GN, GQ, GW, KE, KM, LR, LS, LY, MA, MG, ML, MR, MU, MW, MZ, NA, NE, NG, RW, SC, SD, SL, SN, SO, SS, ST, SZ, TD, TG, TN, TZ, UG, ZA, ZM, ZW };

/** A country's flag by its name (any usual spelling) or alpha-2 code; nothing when it isn't a known country. */
export function CountryFlag({ country, width = 20 }: { country: string | null | undefined; width?: number }) {
  const found = findCountry(country);
  const flag = found && FLAGS[found.code];
  if (!flag) return null;
  return (
    <Box
      component="span"
      sx={{
        display: "inline-flex",
        width,
        flexShrink: 0,
        borderRadius: 0.5,
        overflow: "hidden",
        boxShadow: (t) => `0 0 0 1px ${t.palette.divider}`,
        "& svg": { display: "block", width: "100%", height: "auto" },
      }}
    >
      {React.createElement(flag, { "aria-hidden": true })}
    </Box>
  );
}

/** A country's name with its flag before it; plain text for anything that isn't a country. */
export function CountryName({ name }: { name: string }) {
  return (
    <Stack direction="row" spacing={1} component="span" sx={{ alignItems: "center", display: "inline-flex" }}>
      <CountryFlag country={name} />
      <Typography component="span" variant="inherit">
        {name}
      </Typography>
    </Stack>
  );
}
