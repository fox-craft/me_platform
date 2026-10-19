"use client";

import * as React from "react";
import { Badge, Button, Chip, Stack, Typography } from "@mui/material";
import FilterAltRoundedIcon from "@mui/icons-material/FilterAltRounded";
import { FilterDrawer } from "./FilterDrawer";
import { CountryFlag } from "@/components/geo/CountryFlag";
import { optionLabel, useFilterFields } from "@/lib/dashboard/filter-fields";
import {
  activeCount,
  scopeFilter,
  useDashboardFilters,
  type DashboardFilters,
  type FilterScope,
} from "@/lib/dashboard/filters";
import { useFilterOptions } from "@/lib/dashboard/queries";

/** Picked values shown per filter on the page before the rest collapse into "+N more". */
const MAX_CHIPS_PER_FILTER = 2;

/**
 * The page's filter controls, top right of a dashboard: the picked filters as removable chips
 * (a few per filter, the rest behind a "+N more" chip that opens the drawer) and the button
 * opening the filter drawer.
 */
export function FilterBar({
  scope = {},
  kpiIds,
  omit = [],
}: {
  /** the page's own level: its program/project aren't offered as filters */
  scope?: FilterScope;
  /** the page's KPIs, to offer only those */
  kpiIds?: string[];
  /** filters that don't apply to the page's data (not offered, not counted) */
  omit?: readonly (keyof DashboardFilters)[];
}) {
  const { filters, update } = useDashboardFilters();
  const [open, setOpen] = React.useState(false);
  const allFields = useFilterFields(scope, kpiIds);
  const fields = React.useMemo(() => allFields.filter((f) => !omit.includes(f.key)), [allFields, omit]);
  const options = useFilterOptions(scopeFilter(scope));
  const count = activeCount(filters, scope, omit);

  return (
    <Stack
      direction="row"
      sx={{ flexWrap: "wrap", gap: 1, alignItems: "center", justifyContent: { md: "flex-end" }, minWidth: 0 }}
    >
      {fields.map((field) => {
        const values: (string | number)[] = filters[field.key];
        const hidden = values.length - MAX_CHIPS_PER_FILTER;
        return (
          <React.Fragment key={field.key}>
            {values.slice(0, MAX_CHIPS_PER_FILTER).map((value) => (
              <Chip
                key={value}
                size="small"
                icon={field.key === "admin0En" ? <CountryFlag country={String(value)} width={18} /> : undefined}
                label={
                  field.key === "disaggregate" || field.key === "admin0En"
                    ? optionLabel(field, value)
                    : `${field.label}: ${optionLabel(field, value)}`
                }
                onDelete={() => update({ [field.key]: values.filter((v) => v !== value) })}
                sx={{ maxWidth: 240, "& .MuiChip-icon": { ml: 1 } }}
              />
            ))}
            {hidden > 0 && (
              <Chip
                size="small"
                variant="outlined"
                label={`+${hidden} more`}
                title={`${values.length} ${field.plural.toLowerCase()} selected`}
                onClick={() => setOpen(true)}
              />
            )}
          </React.Fragment>
        );
      })}
      {filters.onTrack != null && !omit.includes("onTrack") && (
        <Chip
          size="small"
          label={filters.onTrack ? "On track" : "Off track"}
          onDelete={() => update({ onTrack: null })}
        />
      )}
      <Badge badgeContent={count} color="primary">
        <Button variant="outlined" startIcon={<FilterAltRoundedIcon />} onClick={() => setOpen(true)}>
          Filters
        </Button>
      </Badge>
      <FilterDrawer
        open={open}
        onClose={() => setOpen(false)}
        fields={fields}
        scope={scope}
        knownAreas={options.data?.areas}
        omit={omit}
      />
    </Stack>
  );
}
