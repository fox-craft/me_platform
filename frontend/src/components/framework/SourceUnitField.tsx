"use client";

import * as React from "react";
import { MenuItem, Stack, TextField } from "@mui/material";
import { flattenTree } from "@/lib/iam/api";
import { useEntityTree } from "@/lib/iam/queries";
import type { Entity } from "@/types/iam";

const containsId = (node: Entity, id: string): boolean =>
  node.id === id || (node.children ?? []).some((child) => containsId(child, id));

/**
 * Where a KPI's data comes from: the institution (a top-level entity) and, optionally, one of its
 * sub units. The value is the unit's id, or the institution's when no unit is picked; null = no source.
 * Hidden when the caller can't list entities.
 */
export function SourceUnitField({
  value,
  onChange,
}: {
  value: string | null;
  onChange: (entityId: string | null) => void;
}) {
  const tree = useEntityTree();
  const [picked, setPicked] = React.useState<string | null>(null);
  if (tree.isError) return null;

  const institutions = tree.data ?? [];
  const holding = value ? institutions.find((i) => containsId(i, value))?.id : undefined;
  const institutionId = picked ?? holding ?? (institutions.length === 1 && value ? institutions[0].id : "");
  const institution = institutions.find((i) => i.id === institutionId);
  const units = flattenTree(institution?.children ?? [], 1);

  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
      <TextField
        select
        label="Source institution"
        value={institutionId}
        onChange={(e) => {
          setPicked(e.target.value);
          onChange(e.target.value || null);
        }}
        fullWidth
      >
        <MenuItem value="">
          <em>None</em>
        </MenuItem>
        {institutions.map((i) => (
          <MenuItem key={i.id} value={i.id}>
            {i.name}
          </MenuItem>
        ))}
      </TextField>
      <TextField
        select
        label="Source unit"
        value={value && value !== institutionId ? value : ""}
        onChange={(e) => onChange(e.target.value || institutionId || null)}
        disabled={!institution || units.length === 0}
        helperText="The unit that supplies the data."
        fullWidth
      >
        <MenuItem value="">
          <em>Whole institution</em>
        </MenuItem>
        {units.map(({ entity, depth }) => (
          <MenuItem key={entity.id} value={entity.id} sx={{ pl: 2 + (depth - 1) * 2 }}>
            {entity.name}
          </MenuItem>
        ))}
      </TextField>
    </Stack>
  );
}
