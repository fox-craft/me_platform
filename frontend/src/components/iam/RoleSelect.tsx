"use client";

import { Autocomplete, Chip, TextField, Typography } from "@mui/material";
import { DATA_SCOPE_LABELS, type Role } from "@/types/iam";

/** Multi-select of roles by name, showing each role's display name and scope. */
export function RoleSelect({
  roles,
  value,
  onChange,
  helperText = "Roles give the user their default permissions and data scope.",
}: {
  roles: Role[];
  value: string[];
  onChange: (names: string[]) => void;
  helperText?: string;
}) {
  const selected = roles.filter((r) => value.includes(r.name));
  return (
    <Autocomplete
      multiple
      options={roles}
      value={selected}
      onChange={(_, next) => onChange(next.map((r) => r.name))}
      getOptionLabel={(r) => r.displayName ?? r.name}
      isOptionEqualToValue={(a, b) => a.id === b.id}
      renderOption={(props, r) => {
        const { key, ...rest } = props as typeof props & { key: string };
        return (
          <li key={key} {...rest}>
            <div>
              <Typography variant="body2">{r.displayName ?? r.name}</Typography>
              <Typography variant="caption" color="text.secondary">
                {r.dataScope ? DATA_SCOPE_LABELS[r.dataScope] : ""}
                {r.description ? ` · ${r.description}` : ""}
              </Typography>
            </div>
          </li>
        );
      }}
      renderValue={(items, getItemProps) =>
        items.map((r, index) => {
          const { key, ...itemProps } = getItemProps({ index });
          return <Chip key={key} size="small" label={r.displayName ?? r.name} {...itemProps} />;
        })
      }
      renderInput={(params) => <TextField {...params} label="Roles" helperText={helperText} />}
    />
  );
}
