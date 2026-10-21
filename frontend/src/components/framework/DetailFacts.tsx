"use client";

import * as React from "react";
import { Stack, Typography } from "@mui/material";

/**
 * The qualitative details of a project, program or KPI as one wrapping row under the page header:
 * chips first, then "label: value" facts, then anything else (areas, links), so the details use the
 * whole width and take as little height as they can.
 */
export function DetailFacts({
  chips,
  facts,
  children,
}: {
  chips?: React.ReactNode;
  facts?: readonly (readonly [string, React.ReactNode])[];
  children?: React.ReactNode;
}) {
  return (
    <Stack
      direction="row"
      sx={{ flexWrap: "wrap", alignItems: "center", columnGap: 2, rowGap: 0.75, mt: -2, minWidth: 0 }}
    >
      {chips}
      {(facts ?? [])
        .filter(([, value]) => value != null && value !== "" && value !== false)
        .map(([label, value]) => (
          <Typography key={label} variant="body2" component="span">
            <Typography component="span" variant="body2" color="text.secondary">
              {label}:
            </Typography>{" "}
            {value}
          </Typography>
        ))}
      {children}
    </Stack>
  );
}
