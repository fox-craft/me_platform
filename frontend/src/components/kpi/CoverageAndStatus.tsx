"use client";

import * as React from "react";
import { Card, Chip, Grid, Stack, Typography } from "@mui/material";
import { CountryFlag } from "@/components/geo/CountryFlag";
import { KpiStatusPie, type KpiStatusSplit } from "./KpiStatusPie";
import type { AdminAreas } from "@/types/framework";

/**
 * The detail of the row selected in a programs/projects performance table: the regions and
 * countries it covers, and how its KPIs split by status.
 */
export function CoverageAndStatus({
  title,
  areas,
  counts,
}: {
  /** the selected program or project, e.g. "SEED · Seed Systems" */
  title: string;
  areas: AdminAreas | null | undefined;
  counts: KpiStatusSplit;
}) {
  const regions = areas?.region ?? [];
  const countries = areas?.admin0 ?? [];
  const finer = [...(areas?.admin1 ?? []), ...(areas?.admin2 ?? [])];

  return (
    <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
      <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>
        {title}
      </Typography>
      <Grid container spacing={3}>
        <Grid size={{ xs: 12, md: 6 }}>
          <Stack spacing={1.5}>
            <Typography variant="overline" color="text.secondary" sx={{ lineHeight: 1.4 }}>
              Coverage
            </Typography>
            {regions.length === 0 && countries.length === 0 ? (
              <Typography variant="body2" color="text.secondary">
                No regions or countries recorded yet.
              </Typography>
            ) : (
              <>
                {regions.length > 0 && (
                  <Stack spacing={0.5}>
                    <Typography variant="caption" color="text.secondary">
                      {regions.length === 1 ? "Region" : `${regions.length} regions`}
                    </Typography>
                    <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
                      {regions.map((r) => (
                        <Chip key={r} size="small" variant="outlined" label={r} />
                      ))}
                    </Stack>
                  </Stack>
                )}
                {countries.length > 0 && (
                  <Stack spacing={0.5}>
                    <Typography variant="caption" color="text.secondary">
                      {countries.length === 1 ? "Country" : `${countries.length} countries`}
                    </Typography>
                    <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
                      {countries.map((c) => (
                        <Chip
                          key={c}
                          size="small"
                          icon={<CountryFlag country={c} width={18} />}
                          label={c}
                          sx={{ "& .MuiChip-icon": { ml: 1 } }}
                        />
                      ))}
                    </Stack>
                  </Stack>
                )}
                {finer.length > 0 && (
                  <Typography variant="caption" color="text.secondary">
                    Sub-national: {finer.join(", ")}
                  </Typography>
                )}
              </>
            )}
          </Stack>
        </Grid>
        <Grid size={{ xs: 12, md: 6 }}>
          <Stack spacing={1.5}>
            <Typography variant="overline" color="text.secondary" sx={{ lineHeight: 1.4 }}>
              KPI status
            </Typography>
            <KpiStatusPie counts={counts} />
          </Stack>
        </Grid>
      </Grid>
    </Card>
  );
}
