"use client";

import * as React from "react";
import {
  Alert,
  Box,
  Button,
  Chip,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  Tab,
  Tabs,
  TextField,
  Typography,
} from "@mui/material";
import { PermissionPicker } from "./PermissionPicker";
import { RoleSelect } from "./RoleSelect";
import { AssignmentFields } from "./AssignmentFields";
import { RESTRICTIONS } from "./RoleFormDialog";
import { flattenTree, fullName } from "@/lib/iam/api";
import { useSaveUserAccess, useUserAccess } from "@/lib/iam/queries";
import { errorMessage } from "@/lib/notify";
import {
  AUTH_PROVIDER_LABELS,
  DATA_SCOPE_LABELS,
  USER_STATUS_LABELS,
  type DataScope,
  type Entity,
  type PermissionCatalog,
  type Role,
  type User,
  type UserAccess,
  type UserAccessRequest,
} from "@/types/iam";

interface FormState extends UserAccessRequest {
  firstName: string;
  lastName: string;
  entityId: string;
  roleNames: string[];
}

type Tri = "inherit" | "on" | "off";
const toTri = (v: boolean | null | undefined): Tri => (v == null ? "inherit" : v ? "on" : "off");
const fromTri = (v: Tri): boolean | null => (v === "inherit" ? null : v === "on");

/**
 * A user's profile, organisation and access. Access = roles' defaults, then per-user
 * overrides: data scope, privacy restrictions, extra or removed permissions, and the
 * programs/projects program- and project-scoped roles are limited to.
 */
export function UserAccessDialog({
  user,
  roles,
  entities,
  catalog,
  onClose,
  onSaved,
}: {
  user: User | null;
  roles: Role[];
  entities: Entity[];
  catalog: PermissionCatalog;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [tab, setTab] = React.useState(0);
  const accessQuery = useUserAccess(user?.id ?? "", { enabled: !!user });
  const access = accessQuery.data ?? null;
  const saveAccess = useSaveUserAccess();
  const saving = saveAccess.isPending;
  const error = accessQuery.error
    ? errorMessage(accessQuery.error)
    : saveAccess.error
      ? errorMessage(saveAccess.error)
      : null;
  const entityOptions = React.useMemo(() => flattenTree(entities), [entities]);

  // the form starts from the loaded access; `draft` holds it once the admin edits anything
  const [draft, setDraft] = React.useState<FormState | null>(null);
  const form: FormState | null = draft ?? (user && access ? toForm(user, access) : null);

  // what the currently selected roles grant, for locking checkboxes and the "remove" list
  const selectedRoles = React.useMemo(
    () => roles.filter((r) => form?.roleNames.includes(r.name)),
    [roles, form?.roleNames],
  );
  const rolePermissions = React.useMemo(
    () => [...new Set(selectedRoles.flatMap((r) => r.permissions))],
    [selectedRoles],
  );
  const roleCatalog = React.useMemo(() => {
    const out: PermissionCatalog = {};
    Object.entries(catalog).forEach(([category, perms]) => {
      const kept = perms.filter((p) => rolePermissions.includes(p.code) && p.code !== "*");
      if (kept.length) out[category] = kept;
    });
    return out;
  }, [catalog, rolePermissions]);

  const setForm = (update: (f: FormState) => FormState) => {
    if (form) setDraft(update(form));
  };
  const set = <K extends keyof FormState>(key: K, value: FormState[K]) => setForm((f) => ({ ...f, [key]: value }));

  function save() {
    if (!user || !form) return;
    const nameChanged =
      form.firstName !== user.firstName || form.lastName !== (user.lastName === "-" ? "" : user.lastName);
    saveAccess.mutate(
      {
        user,
        name: nameChanged ? { firstName: form.firstName, lastName: form.lastName || "-" } : undefined,
        entityId: form.entityId && form.entityId !== user.entity?.id ? form.entityId : undefined,
        access: {
          roleNames: form.roleNames,
          grantedPermissions: form.grantedPermissions.filter((p) => !rolePermissions.includes(p)),
          revokedPermissions: form.revokedPermissions.filter((p) => rolePermissions.includes(p)),
          dataScope: form.dataScope,
          publishedOnly: form.publishedOnly,
          donorKpisOnly: form.donorKpisOnly,
          aggregatesOnly: form.aggregatesOnly,
          programIds: form.programIds,
          projectIds: form.projectIds,
        },
      },
      { onSuccess: onSaved },
    );
  }

  const effectiveScope: DataScope | undefined =
    form?.dataScope ??
    (selectedRoles.length
      ? (["GLOBAL", "TENANT", "PROGRAM", "PROJECT"] as DataScope[]).find((s) =>
          selectedRoles.some((r) => r.dataScope === s),
        )
      : "PROJECT");

  return (
    <Dialog open={!!user} onClose={saving ? undefined : onClose} maxWidth="md" fullWidth scroll="paper">
      <DialogTitle>
        {user && (
          <Stack direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap" }}>
            <span>{fullName(user)}</span>
            <Chip size="small" label={USER_STATUS_LABELS[user.status]} variant="outlined" />
          </Stack>
        )}
        <Typography variant="body2" color="text.secondary">
          {user?.email}
          {user?.authProviders?.length
            ? ` · signs in with ${user.authProviders.map((p) => AUTH_PROVIDER_LABELS[p]).join(", ")}`
            : ""}
        </Typography>
      </DialogTitle>
      <Tabs value={tab} onChange={(_, v) => setTab(v)} sx={{ px: 3, borderBottom: 1, borderColor: "divider" }}>
        <Tab label="Profile & roles" />
        <Tab label="Scope & privacy" />
        <Tab label="Permissions" />
        <Tab label="Effective access" />
      </Tabs>
      <DialogContent sx={{ minHeight: 420 }}>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}
        {!form ? (
          !error && (
            <Box sx={{ display: "flex", justifyContent: "center", py: 8 }}>
              <CircularProgress />
            </Box>
          )
        ) : (
          <>
            {tab === 0 && (
              <Stack spacing={2}>
                {user?.status === "ACCESS_REQUEST" && (
                  <Alert severity="info">
                    This person signed in but hasn&apos;t been set up. Choose their entity and roles, save, then use{" "}
                    <strong>Approve</strong> to activate them. They&apos;ll be emailed.
                  </Alert>
                )}
                <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
                  <TextField
                    label="First name"
                    value={form.firstName}
                    onChange={(e) => set("firstName", e.target.value)}
                    fullWidth
                  />
                  <TextField
                    label="Last name"
                    value={form.lastName}
                    onChange={(e) => set("lastName", e.target.value)}
                    fullWidth
                  />
                </Stack>
                <TextField
                  select
                  label="Entity"
                  value={form.entityId}
                  onChange={(e) => set("entityId", e.target.value)}
                  helperText="Moving a user changes which organisation's data they see."
                  fullWidth
                >
                  {entityOptions.map(({ entity, depth }) => (
                    <MenuItem key={entity.id} value={entity.id} sx={{ pl: 2 + depth * 2 }}>
                      {entity.name}
                    </MenuItem>
                  ))}
                </TextField>
                <RoleSelect roles={roles} value={form.roleNames} onChange={(names) => set("roleNames", names)} />
              </Stack>
            )}

            {tab === 1 && (
              <Stack spacing={2.5}>
                <Typography variant="body2" color="text.secondary">
                  By default the user gets the widest scope of their roles, and a restriction applies only if all their
                  roles have it. Override either here.
                </Typography>
                <TextField
                  select
                  label="Data scope"
                  value={form.dataScope ?? ""}
                  onChange={(e) => set("dataScope", (e.target.value || null) as DataScope | null)}
                  sx={{ maxWidth: 420 }}
                >
                  <MenuItem value="">
                    <em>From roles</em>
                  </MenuItem>
                  {Object.entries(DATA_SCOPE_LABELS).map(([value, label]) => (
                    <MenuItem key={value} value={value}>
                      {label}
                    </MenuItem>
                  ))}
                </TextField>
                {RESTRICTIONS.map((r) => (
                  <TextField
                    key={r.key}
                    select
                    label={r.label}
                    value={toTri(form[r.key])}
                    onChange={(e) => set(r.key, fromTri(e.target.value as Tri))}
                    helperText={r.help}
                    sx={{ maxWidth: 420 }}
                  >
                    <MenuItem value="inherit">
                      <em>From roles</em>
                    </MenuItem>
                    <MenuItem value="on">Restricted</MenuItem>
                    <MenuItem value="off">Not restricted</MenuItem>
                  </TextField>
                ))}
                <AssignmentFields
                  scope={effectiveScope}
                  programIds={form.programIds}
                  projectIds={form.projectIds}
                  onChange={(programIds, projectIds) => setForm((f) => ({ ...f, programIds, projectIds }))}
                />
              </Stack>
            )}

            {tab === 2 && (
              <Stack spacing={3}>
                <Box>
                  <Typography variant="subtitle2">Extra permissions</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                    Granted on top of the roles. Greyed-out ones already come from a role.
                  </Typography>
                  <PermissionPicker
                    catalog={catalog}
                    value={form.grantedPermissions}
                    onChange={(codes) => set("grantedPermissions", codes)}
                    locked={rolePermissions}
                  />
                </Box>
                <Box>
                  <Typography variant="subtitle2">Removed permissions</Typography>
                  <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                    Taken away from what the roles grant, for this user only.
                  </Typography>
                  {Object.keys(roleCatalog).length ? (
                    <PermissionPicker
                      catalog={roleCatalog}
                      value={form.revokedPermissions}
                      onChange={(codes) => set("revokedPermissions", codes)}
                    />
                  ) : (
                    <Typography variant="body2" color="text.secondary">
                      The selected roles grant nothing that can be removed individually.
                    </Typography>
                  )}
                </Box>
              </Stack>
            )}

            {tab === 3 && access && (
              <Stack spacing={2}>
                <Alert severity="info" variant="outlined">
                  As last saved. Save your changes to see their effect here.
                </Alert>
                <Stack direction="row" spacing={1} sx={{ flexWrap: "wrap", gap: 1 }}>
                  <Chip label={`Scope: ${DATA_SCOPE_LABELS[access.effectivePolicy.scope]}`} color="primary" />
                  {access.effectivePolicy.publishedOnly && <Chip label="Published only" />}
                  {access.effectivePolicy.donorKpisOnly && <Chip label="Donor KPIs only" />}
                  {access.effectivePolicy.aggregatesOnly && <Chip label="Aggregates only" />}
                </Stack>
                <Box>
                  <Typography variant="subtitle2" sx={{ mb: 1 }}>
                    Permissions ({access.effectivePermissions.length})
                  </Typography>
                  <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.75 }}>
                    {access.effectivePermissions.map((p) => (
                      <Chip
                        key={p}
                        size="small"
                        variant={access.grantedPermissions.includes(p) ? "filled" : "outlined"}
                        label={p === "*" ? "Everything (*)" : p}
                        sx={{ fontFamily: "monospace" }}
                      />
                    ))}
                  </Stack>
                  {access.grantedPermissions.length > 0 && (
                    <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: "block" }}>
                      Filled chips are granted to this user directly.
                    </Typography>
                  )}
                </Box>
              </Stack>
            )}
          </>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={saving}>
          Close
        </Button>
        <Button variant="contained" onClick={save} disabled={saving || !form || !form.firstName}>
          {saving ? "Saving…" : "Save"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function toForm(user: User, a: UserAccess): FormState {
  return {
    firstName: user.firstName,
    lastName: user.lastName === "-" ? "" : user.lastName,
    entityId: user.entity?.id ?? "",
    roleNames: a.roleNames,
    grantedPermissions: a.grantedPermissions,
    revokedPermissions: a.revokedPermissions,
    dataScope: a.dataScopeOverride,
    publishedOnly: a.publishedOnlyOverride,
    donorKpisOnly: a.donorKpisOnlyOverride,
    aggregatesOnly: a.aggregatesOnlyOverride,
    programIds: a.programIds,
    projectIds: a.projectIds,
  };
}
