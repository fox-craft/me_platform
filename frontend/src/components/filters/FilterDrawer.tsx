"use client";

import * as React from "react";
import {
  Box,
  Button,
  Chip,
  Divider,
  Drawer,
  IconButton,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import { MultiSelectField } from "./MultiSelectField";
import { AdminAreaSelect, type KnownArea } from "@/components/geo/AdminAreaSelect";
import { optionLabel, type FilterField } from "@/lib/dashboard/filter-fields";
import {
  activeCount,
  matchesPreset,
  periodPresets,
  useDashboardFilters,
  type DashboardFilters,
  type FilterScope,
} from "@/lib/dashboard/filters";

const SECTIONS: FilterField["section"][] = ["Period", "Scope", "Location", "Breakdown", "Data quality"];
const DRAWER_WIDTH = 420;

/**
 * The dashboard filters, as a right-hand drawer: predefined periods, then a multi-select per
 * filter grouped by section, each listing what is picked; the location filters cascade
 * (region → country → sub-national area). Changes apply as they are made.
 */
export function FilterDrawer({
  open,
  onClose,
  fields,
  scope,
  knownAreas,
  omit = [],
}: {
  open: boolean;
  onClose: () => void;
  fields: FilterField[];
  scope: FilterScope;
  /** the areas found in the outcome data, for the sub-national choices */
  knownAreas?: KnownArea[];
  /** filters the page doesn't offer: left out of the choices and the applied count */
  omit?: readonly (keyof DashboardFilters)[];
}) {
  const { filters, update, clear } = useDashboardFilters();
  const presets = React.useMemo(() => periodPresets(), []);
  const count = activeCount(filters, scope, omit);

  return (
    <Drawer
      anchor="right"
      open={open}
      onClose={onClose}
      slotProps={{ paper: { sx: { width: { xs: "100%", sm: DRAWER_WIDTH }, display: "flex", flexDirection: "column" } } }}
    >
      <Stack direction="row" sx={{ px: 2.5, py: 2, alignItems: "center", justifyContent: "space-between" }}>
        <Stack>
          <Typography variant="h6" sx={{ fontWeight: 700 }}>
            Filters
          </Typography>
          <Typography variant="caption" color="text.secondary">
            {count ? `${count} applied` : "Showing everything"}
          </Typography>
        </Stack>
        <IconButton onClick={onClose} aria-label="Close filters">
          <CloseRoundedIcon />
        </IconButton>
      </Stack>
      <Divider />

      <Box sx={{ flex: 1, overflowY: "auto", px: 2.5, py: 2 }}>
        <Stack spacing={3}>
          <Stack spacing={1}>
            <Typography variant="overline" color="text.secondary">
              Quick periods
            </Typography>
            <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
              {presets.map((preset) => {
                const active = matchesPreset(filters, preset);
                return (
                  <Chip
                    key={preset.id}
                    label={preset.label}
                    color={active ? "primary" : "default"}
                    variant={active ? "filled" : "outlined"}
                    onClick={() => update(preset.period)}
                  />
                );
              })}
            </Stack>
          </Stack>

          {SECTIONS.map((section) => {
            const inSection = fields.filter((f) => f.section === section);
            if (inSection.length === 0) return null;
            return (
              <Stack key={section} spacing={2}>
                <Typography variant="overline" color="text.secondary">
                  {section}
                </Typography>
                {section === "Location" ? (
                  <AdminAreaSelect value={filters} onChange={update} knownAreas={knownAreas} />
                ) : (
                  inSection.map((field) => (
                    <MultiSelectField
                      key={field.key}
                      label={field.plural}
                      options={field.options}
                      loading={field.loading}
                      value={filters[field.key]}
                      onChange={(value) => update({ [field.key]: value })}
                      labelOf={(value) => optionLabel(field, value)}
                    />
                  ))
                )}
                {section === "Data quality" && !omit.includes("onTrack") && (
                  <Stack spacing={0.75}>
                    <Typography variant="caption" color="text.secondary">
                      Against target
                    </Typography>
                    <ToggleButtonGroup
                      exclusive
                      size="small"
                      fullWidth
                      value={filters.onTrack == null ? "any" : filters.onTrack ? "on" : "off"}
                      onChange={(_, v) => v && update({ onTrack: v === "any" ? null : v === "on" })}
                    >
                      <ToggleButton value="any" sx={{ textTransform: "none" }}>
                        Any
                      </ToggleButton>
                      <ToggleButton value="on" sx={{ textTransform: "none" }}>
                        On track
                      </ToggleButton>
                      <ToggleButton value="off" sx={{ textTransform: "none" }}>
                        Off track
                      </ToggleButton>
                    </ToggleButtonGroup>
                  </Stack>
                )}
              </Stack>
            );
          })}
        </Stack>
      </Box>

      <Divider />
      <Stack direction="row" spacing={1.5} sx={{ px: 2.5, py: 2, justifyContent: "space-between" }}>
        <Button onClick={clear} disabled={count === 0}>
          Clear all
        </Button>
        <Button variant="contained" onClick={onClose}>
          Done
        </Button>
      </Stack>
    </Drawer>
  );
}
