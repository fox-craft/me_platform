"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Checkbox,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  FormControl,
  FormControlLabel,
  FormGroup,
  FormHelperText,
  FormLabel,
  MenuItem,
  Stack,
  TextField,
} from "@mui/material";
import { AssignmentFields } from "./AssignmentFields";
import { RoleSelect } from "./RoleSelect";
import { flattenTree } from "@/lib/iam/api";
import { useCreateUser } from "@/lib/iam/queries";
import { errorMessage } from "@/lib/notify";
import type { AuthProvider, CreateUserRequest, Entity, Role } from "@/types/iam";

const PROVIDERS: { value: AuthProvider; label: string; help: string }[] = [
  {
    value: "PASSWORD",
    label: "Email & password",
    help: "They get a temporary password and must change it on first sign-in.",
  },
  { value: "MICROSOFT_ENTRA", label: "Microsoft", help: "Sign in with their organisation's Microsoft account." },
  { value: "GOOGLE", label: "Google", help: "Sign in with the Google account of this email." },
];

/**
 * Invite (create) a user: organisation, roles and how they sign in. They are active at once
 * and receive an IITA invitation email with sign-in instructions; finer access (extra
 * permissions, overrides) is set afterwards from the user's access dialog.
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

  function toggleProvider(p: AuthProvider, checked: boolean) {
    set("authProviders", checked ? [...form.authProviders, p] : form.authProviders.filter((x) => x !== p));
  }

  function save() {
    createUser.mutate({ ...form, email: form.email.trim().toLowerCase() }, { onSuccess: onCreated });
  }

  const valid =
    /\S+@\S+\.\S+/.test(form.email) &&
    form.firstName &&
    form.lastName &&
    form.entityId &&
    form.authProviders.length > 0;

  return (
    <Dialog open={open} onClose={saving ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>Invite user</DialogTitle>
      <DialogContent dividers>
        <DialogContentText variant="body2" sx={{ mb: 2 }}>
          The user is active immediately and receives an email from the platform with their role, organisation and
          sign-in instructions.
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
          <FormControl required error={form.authProviders.length === 0}>
            <FormLabel sx={{ typography: "body2", mb: 0.5 }}>Sign-in methods</FormLabel>
            <FormGroup>
              {PROVIDERS.map((p) => (
                <FormControlLabel
                  key={p.value}
                  control={
                    <Checkbox
                      size="small"
                      checked={form.authProviders.includes(p.value)}
                      onChange={(e) => toggleProvider(p.value, e.target.checked)}
                    />
                  }
                  label={p.label}
                />
              ))}
            </FormGroup>
            <FormHelperText>
              {form.authProviders.length === 0
                ? "Pick at least one."
                : PROVIDERS.filter((p) => form.authProviders.includes(p.value))
                    .map((p) => p.help)
                    .join(" ")}
            </FormHelperText>
          </FormControl>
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
    authProviders: ["PASSWORD"],
    programIds: [],
    projectIds: [],
  };
}
