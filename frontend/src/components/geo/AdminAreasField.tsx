"use client";

import * as React from "react";
import { Stack, Typography } from "@mui/material";
import { AdminAreaSelect } from "./AdminAreaSelect";
import { CountryFlag } from "./CountryFlag";
import type { AdminAreas } from "@/types/framework";

/** The four admin levels of a project or activity in a form: the cascading selectors over AdminAreas. */
export function AdminAreasField({
  value,
  onChange,
}: {
  value: AdminAreas | null | undefined;
  onChange: (areas: AdminAreas) => void;
}) {
  const areas = {
    region: value?.region ?? [],
    admin0: value?.admin0 ?? [],
    admin1: value?.admin1 ?? [],
    admin2: value?.admin2 ?? [],
  };
  return (
    <AdminAreaSelect
      withAdmin2
      emptyText="None"
      value={{ region: areas.region, admin0En: areas.admin0, admin1En: areas.admin1, admin2: areas.admin2 }}
      onChange={(patch) =>
        onChange({
          region: patch.region ?? areas.region,
          admin0: patch.admin0En ?? areas.admin0,
          admin1: patch.admin1En ?? areas.admin1,
          admin2: patch.admin2 ?? areas.admin2,
        })
      }
    />
  );
}

/** Where a project or activity takes place, read-only: countries with their flags, then the finer levels. */
export function AdminAreasText({ areas, max = 4 }: { areas: AdminAreas | null | undefined; max?: number }) {
  const countries = areas?.admin0 ?? [];
  const finer = [...(areas?.admin1 ?? []), ...(areas?.admin2 ?? [])];
  const regions = areas?.region ?? [];
  if (!countries.length && !finer.length && !regions.length) return null;
  const hidden = countries.length - max;
  return (
    <Stack direction="row" component="span" sx={{ flexWrap: "wrap", columnGap: 1.25, rowGap: 0.25, alignItems: "center" }}>
      {countries.length === 0 && regions.length > 0 && (
        <Typography variant="caption" color="text.secondary" component="span">
          {regions.join(", ")}
        </Typography>
      )}
      {countries.slice(0, max).map((name) => (
        <Stack key={name} direction="row" spacing={0.5} component="span" sx={{ alignItems: "center" }}>
          <CountryFlag country={name} width={16} />
          <Typography variant="caption" component="span">
            {name}
          </Typography>
        </Stack>
      ))}
      {hidden > 0 && (
        <Typography variant="caption" color="text.secondary" component="span" title={countries.slice(max).join(", ")}>
          +{hidden} more
        </Typography>
      )}
      {finer.length > 0 && (
        <Typography variant="caption" color="text.secondary" component="span" title={finer.join(", ")}>
          · {finer.slice(0, 3).join(", ")}
          {finer.length > 3 ? ` +${finer.length - 3}` : ""}
        </Typography>
      )}
    </Stack>
  );
}
