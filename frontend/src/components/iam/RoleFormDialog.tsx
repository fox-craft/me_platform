"use client";

import * as React from "react";
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  FormControlLabel,
  FormHelperText,
  MenuItem,
  Stack,
  Switch,
  TextField,
  Typography,
} from "@mui/material";
import { PermissionPicker } from "./PermissionPicker";
import { useSaveRole } from "@/lib/iam/queries";
import { errorMessage } from "@/lib/notify";
import { DATA_SCOPE_LABELS, type DataScope, type PermissionCatalog, type Role, type RoleRequest } from "@/types/iam";

const EMPTY: RoleRequest = {
  name: "",
  displayName: "",
  description: "",
  dataScope: "TENANT",
  publishedOnly: false,
  donorKpisOnly: false,
  aggregatesOnly: false,
  permissions: [],
};

export const RESTRICTIONS: {
  key: "publishedOnly" | "donorKpisOnly" | "aggregatesOnly";
  label: string;
  help: string;
}[] = [
  { key: "publishedOnly", label: "Published data only", help: "Only approved (published) outcomes are visible." },
  { key: "donorKpisOnly", label: "Donor-relevant KPIs only", help: "Only KPIs flagged as donor relevant." },
  {
    key: "aggregatesOnly",
    label: "Aggregates only",
    help: "Only KPI totals: no breakdowns, no sub-national detail, no raw data logs.",
  },
];

/** Create a role, or edit one (built-in roles can't be renamed). */
export function RoleFormDialog({
  open,
  role,
  catalog,
  onClose,
  onSaved,
}: {
  open: boolean;
  role: Role | null;
  catalog: PermissionCatalog;
  onClose: () => void;
  onSaved: () => void;
}) {
  const saveRole = useSaveRole();
  // mounted per open (keyed by the role), so state starts from the props
  const [form, setForm] = React.useState<RoleRequest>(() =>
    role
      ? {
          name: role.name,
          displayName: role.displayName ?? role.name,
          description: role.description ?? "",
          dataScope: role.dataScope ?? "PROJECT",
          publishedOnly: role.publishedOnly,
          donorKpisOnly: role.donorKpisOnly,
          aggregatesOnly: role.aggregatesOnly,
          permissions: role.permissions,
        }
      : EMPTY,
  );
  const saving = saveRole.isPending;
  const error = saveRole.error ? errorMessage(saveRole.error) : null;

  const set = <K extends keyof RoleRequest>(key: K, value: RoleRequest[K]) => setForm((f) => ({ ...f, [key]: value }));

  function save() {
    const body = { ...form, name: form.name.trim().toUpperCase().replace(/\s+/g, "_") };
    saveRole.mutate({ id: role?.id, body }, { onSuccess: onSaved });
  }

  return (
    <Dialog open={open} onClose={saving ? undefined : onClose} maxWidth="md" fullWidth scroll="paper">
      <DialogTitle>{role ? `Edit role · ${role.displayName ?? role.name}` : "New role"}</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={3}>
          {error && <Alert severity="error">{error}</Alert>}
          {role?.system && (
            <Alert severity="info" variant="outlined">
              Built-in role. Changes apply to all {role.userCount ?? 0} of its users immediately; you can restore the
              defaults later with <strong>Reset to defaults</strong>.
            </Alert>
          )}
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Display name"
              value={form.displayName}
              onChange={(e) => set("displayName", e.target.value)}
              required
              fullWidth
            />
            <TextField
              label="Code"
              value={form.name}
              onChange={(e) => set("name", e.target.value.toUpperCase().replace(/[^A-Z0-9_]/g, "_"))}
              helperText="Upper case, e.g. FIELD_SUPERVISOR"
              disabled={role?.system}
              required
              fullWidth
            />
          </Stack>
          <TextField
            label="Description"
            value={form.description}
            onChange={(e) => set("description", e.target.value)}
            multiline
            minRows={2}
            fullWidth
          />

          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Data scope & privacy
            </Typography>
            <Stack spacing={1.5}>
              <TextField
                select
                label="Data scope"
                value={form.dataScope}
                onChange={(e) => set("dataScope", e.target.value as DataScope)}
                helperText="How far the permissions reach. Program/project scopes use each user's assigned programs/projects."
                sx={{ maxWidth: 420 }}
              >
                {Object.entries(DATA_SCOPE_LABELS).map(([value, label]) => (
                  <MenuItem key={value} value={value}>
                    {label}
                  </MenuItem>
                ))}
              </TextField>
              {RESTRICTIONS.map((r) => (
                <Box key={r.key}>
                  <FormControlLabel
                    control={<Switch checked={form[r.key]} onChange={(e) => set(r.key, e.target.checked)} />}
                    label={r.label}
                  />
                  <FormHelperText sx={{ mt: -0.5, ml: 6 }}>{r.help}</FormHelperText>
                </Box>
              ))}
            </Stack>
          </Box>

          <Box>
            <Typography variant="subtitle2" sx={{ mb: 1 }}>
              Default permissions ({form.permissions.length})
            </Typography>
            <PermissionPicker
              catalog={catalog}
              value={form.permissions}
              onChange={(codes) => set("permissions", codes)}
            />
          </Box>
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button variant="contained" onClick={save} disabled={saving || !form.name || !form.displayName}>
          {saving ? "Saving…" : role ? "Save changes" : "Create role"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
