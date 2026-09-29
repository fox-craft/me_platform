"use client";

import { useEffect, useState } from "react";
import {
  Box,
  Button,
  FormControlLabel,
  IconButton,
  MenuItem,
  Stack,
  Switch,
  TextField,
  Typography,
} from "@mui/material";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import { DEFAULT_FILTERS, glass, refLabel, type DataLogFilters, type Ref } from "./map-config";

/** Data log filters; every field is optional. Floats under the map header. */
export function MapFilterPanel({
  filters,
  onChange,
  programs,
  projects,
  onClose,
}: {
  filters: DataLogFilters;
  onChange: (filters: DataLogFilters) => void;
  programs: Ref[];
  projects: Ref[];
  onClose: () => void;
}) {
  // asset uid is typed, so apply it after a pause rather than on every key
  const [assetUid, setAssetUid] = useState(filters.assetUid ?? "");
  useEffect(() => {
    const timer = setTimeout(() => {
      if ((filters.assetUid ?? "") !== assetUid) onChange({ ...filters, assetUid: assetUid || undefined });
    }, 450);
    return () => clearTimeout(timer);
  }, [assetUid, filters, onChange]);

  const active = Boolean(filters.programId || filters.projectId || filters.assetUid || !filters.latestOnly);

  return (
    <Box sx={[glass, { p: 1.5 }]}>
      <Stack direction="row" sx={{ alignItems: "center", justifyContent: "space-between", mb: 1 }}>
        <Typography variant="subtitle2">Filters</Typography>
        <Stack direction="row" sx={{ alignItems: "center" }}>
          <Button
            size="small"
            disabled={!active}
            onClick={() => {
              setAssetUid("");
              onChange(DEFAULT_FILTERS);
            }}
          >
            Reset
          </Button>
          <IconButton size="small" onClick={onClose} aria-label="Close filters">
            <CloseRoundedIcon fontSize="small" />
          </IconButton>
        </Stack>
      </Stack>
      <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", sm: "1fr 1fr" }, gap: 1.25 }}>
        <TextField
          select
          size="small"
          label="Program"
          value={filters.programId ?? ""}
          onChange={(e) => onChange({ ...filters, programId: e.target.value || undefined })}
        >
          <MenuItem value="">
            <em>All programs</em>
          </MenuItem>
          {programs.map((p) => (
            <MenuItem key={p.id} value={p.id}>
              {refLabel(p)}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          size="small"
          label="Project"
          value={filters.projectId ?? ""}
          onChange={(e) => onChange({ ...filters, projectId: e.target.value || undefined })}
        >
          <MenuItem value="">
            <em>All projects</em>
          </MenuItem>
          {projects.map((p) => (
            <MenuItem key={p.id} value={p.id}>
              {refLabel(p)}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          size="small"
          label="Kobo asset UID"
          placeholder="Any asset"
          value={assetUid}
          onChange={(e) => setAssetUid(e.target.value)}
        />
        <FormControlLabel
          sx={{ ml: 0, justifyContent: "space-between" }}
          labelPlacement="start"
          control={
            <Switch
              size="small"
              checked={filters.latestOnly}
              onChange={(e) => onChange({ ...filters, latestOnly: e.target.checked })}
            />
          }
          label={<Typography variant="body2">Latest dump only</Typography>}
        />
      </Box>
    </Box>
  );
}
