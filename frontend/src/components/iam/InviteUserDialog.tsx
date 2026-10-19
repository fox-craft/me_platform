"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  MenuItem,
  Stack,
  TextField,
} from "@mui/material";
import { AssignmentFields } from "./AssignmentFields";
import { RoleSelect } from "./RoleSelect";
import { flattenTree } from "@/lib/iam/api";
import { useCreateUser } from "@/lib/iam/queries";
import { errorMessage } from "@/lib/notify";
import type { CreateUserRequest, Entity, Role } from "@/types/iam";

/**
 * Invite (create) a user: organisation (tenant), roles and program/project assignments. The
 * platform saves them as "Invited", creates their Keycloak account (with the tenant and roles)
 * and Keycloak emails them a link to set their password; they become active once that set-up
 * is done. Finer access (extra permissions, overrides) is set afterwards from the access dialog.
 */
export function InviteUserDialog({
  open,
  roles,
  entities,
  onClose,
  onCreated,
}: {
  open: boolean;
  roles: Role[];
  entities: Entity[];
  onClose: () => void;
  onCreated: () => void;
}) {
  const createUser = useCreateUser();
  const entityOptions = React.useMemo(() => flattenTree(entities), [entities]);
  // mounted per open, so the form starts blank each time
  const [form, setForm] = React.useState<CreateUserRequest>(() => blank(entityOptions[0]?.entity.id));
  const saving = createUser.isPending;
  const error = createUser.error ? errorMessage(createUser.error) : null;

  const set = <K extends keyof CreateUserRequest>(key: K, value: CreateUserRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  const selectedRoles = roles.filter((r) => form.roleNames.includes(r.name));

  function save() {
    createUser.mutate({ ...form, email: form.email.trim().toLowerCase() }, { onSuccess: onCreated });
  }

  const valid =
    /\S+@\S+\.\S+/.test(form.email) &&
    form.firstName &&
    form.lastName &&
    form.entityId;

  return (
    <Dialog open={open} onClose={saving ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>Invite user</DialogTitle>
      <DialogContent dividers>
        <DialogContentText variant="body2" sx={{ mb: 2 }}>
          The user gets an email with a link to set their password. Staff whose organisation signs in with single
          sign-on can use that instead with the same email address.
        </DialogContentText>
        <Stack spacing={2}>
          {error && <Alert severity="error">{error}</Alert>}
          <TextField
            label="Email"
            type="email"
            value={form.email}
            onChange={(e) => set("email", e.target.value)}
            required
            fullWidth
            autoFocus
          />
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="First name"
              value={form.firstName}
              onChange={(e) => set("firstName", e.target.value)}
              required
              fullWidth
            />
            <TextField
              label="Last name"
              value={form.lastName}
              onChange={(e) => set("lastName", e.target.value)}
              required
              fullWidth
            />
          </Stack>
          <TextField
            select
            label="Entity"
            value={form.entityId ?? ""}
            onChange={(e) => set("entityId", e.target.value)}
            helperText="The organisation the user belongs to; they see its data."
            required
            fullWidth
          >
            {entityOptions.map(({ entity, depth }) => (
              <MenuItem key={entity.id} value={entity.id} sx={{ pl: 2 + depth * 2 }}>
                {entity.name}
              </MenuItem>
            ))}
          </TextField>
          <RoleSelect roles={roles} value={form.roleNames} onChange={(names) => set("roleNames", names)} />
          <AssignmentFields
            roles={selectedRoles}
            programIds={form.programIds ?? []}
            projectIds={form.projectIds ?? []}
            onChange={(programIds, projectIds) => setForm((f) => ({ ...f, programIds, projectIds }))}
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button variant="contained" onClick={save} disabled={saving || !valid}>
          {saving ? "Sending invitation…" : "Invite"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function blank(entityId?: string): CreateUserRequest {
  return {
    email: "",
    firstName: "",
    lastName: "",
    roleNames: [],
    entityId: entityId ?? null,
    programIds: [],
    projectIds: [],
  };
}
