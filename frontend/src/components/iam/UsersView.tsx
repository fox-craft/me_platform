"use client";

import * as React from "react";
import {
  Alert,
  Avatar,
  Badge,
  Button,
  Card,
  Chip,
  IconButton,
  InputAdornment,
  LinearProgress,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Stack,
  Tab,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Tabs,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import PersonAddRoundedIcon from "@mui/icons-material/PersonAddRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import MoreVertRoundedIcon from "@mui/icons-material/MoreVertRounded";
import ManageAccountsRoundedIcon from "@mui/icons-material/ManageAccountsRounded";
import LockResetRoundedIcon from "@mui/icons-material/LockResetRounded";
import ForwardToInboxRoundedIcon from "@mui/icons-material/ForwardToInboxRounded";
import BlockRoundedIcon from "@mui/icons-material/BlockRounded";
import HowToRegRoundedIcon from "@mui/icons-material/HowToRegRounded";
import ReplayRoundedIcon from "@mui/icons-material/ReplayRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { InviteUserDialog } from "./InviteUserDialog";
import { UserAccessDialog } from "./UserAccessDialog";
import { fullName } from "@/lib/iam/api";
import {
  entityRows,
  useAccessRequestCount,
  useEntityTree,
  useProvisioningStatus,
  usePermissionCatalog,
  useRoles,
  useUserAction,
  useUsers,
} from "@/lib/iam/queries";
import { usePermissions } from "@/lib/permissions";
import { useDebounced } from "@/lib/use-debounced";
import { AUTH_PROVIDER_LABELS, USER_STATUS_LABELS, type ProvisioningStatus, type ProvisioningTarget, type User, type UserStatus } from "@/types/iam";

const STATUS_TABS: { value: UserStatus | ""; label: string }[] = [
  { value: "", label: "All" },
  { value: "ACTIVE", label: "Active" },
  { value: "PENDING_ACTIVATION", label: "Invited" },
  { value: "ACCESS_REQUEST", label: "Access requests" },
  { value: "DEACTIVATED", label: "Deactivated" },
];

const STATUS_COLOR: Record<UserStatus, "success" | "warning" | "default" | "info"> = {
  ACTIVE: "success",
  ACCESS_REQUEST: "warning",
  PENDING: "info",
  PENDING_ACTIVATION: "info",
  DEACTIVATED: "default",
};

/**
 * Users of the admin's entities: invite, edit profile/roles/access, approve access
 * requests (sign-ins nobody set up), send password resets, (de)activate. Account changes are
 * pushed to Keycloak in the background; the Sign-in column shows when that is still pending or failed.
 */
export function UsersView({ initialEntityId, initialStatus }: { initialEntityId?: string; initialStatus?: string }) {
  const { has } = usePermissions();
  const canManage = has("users:manage");

  const [search, setSearch] = React.useState("");
  const [entityId, setEntityId] = React.useState(initialEntityId ?? "");
  const [roleName, setRoleName] = React.useState("");
  const [status, setStatus] = React.useState<UserStatus | "">(
    STATUS_TABS.some((t) => t.value === initialStatus) ? (initialStatus as UserStatus) : "",
  );
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(25);
  const searchTerm = useDebounced(search);

  const users = useUsers({ searchTerm, entityId, roleName, status, page, size });
  const requestCount = useAccessRequestCount();
  const roles = useRoles();
  // role name → display name, derived from the cached roles
  const roleLabels = useRoles({
    select: (list) => Object.fromEntries(list.map((r) => [r.name, r.displayName ?? r.name])) as Record<string, string>,
  });
  const roleLabel = roleLabels.data ?? {};
  const entities = useEntityTree();
  const entityOptions = useEntityTree({ select: entityRows }).data ?? [];
  const catalog = usePermissionCatalog();
  const pageIds = (users.data?.content ?? []).map((u) => u.id);
  const provisioning = useProvisioningStatus(pageIds);
  const userAction = useUserAction();

  const [inviteOpen, setInviteOpen] = React.useState(false);
  const [editing, setEditing] = React.useState<User | null>(null);
  const [menu, setMenu] = React.useState<{ anchor: HTMLElement; user: User } | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  const lookupsReady = !!(roles.data && entities.data && catalog.data);

  // errors are shown by the mutation; swallow them so the confirm dialog just closes
  const act = (
    action: "activate" | "deactivate" | "resetPassword" | "resendInvitation" | "retryProvisioning",
    user: User
  ) =>
    userAction.mutateAsync({ action, user }).catch(() => {});

  const target = menu?.user;
  const closeMenu = () => setMenu(null);

  return (
    <>
      <PageHeader
        title="Users"
        description="Users are only created by administrators. Sign-ins from people nobody set up appear as access requests for you to approve."
        action={
          canManage && (
            <Button
              variant="contained"
              startIcon={<PersonAddRoundedIcon />}
              onClick={() => setInviteOpen(true)}
              disabled={!lookupsReady}
            >
              Invite user
            </Button>
          )
        }
      />

      <Card>
        <Tabs
          value={status}
          onChange={(_, v) => {
            setStatus(v);
            setPage(0);
          }}
          sx={{ px: 2, borderBottom: 1, borderColor: "divider" }}
        >
          {STATUS_TABS.map((t) => (
            <Tab
              key={t.value}
              value={t.value}
              label={
                t.value === "ACCESS_REQUEST" && requestCount.data ? (
                  <Badge color="warning" badgeContent={requestCount.data} sx={{ "& .MuiBadge-badge": { right: -12 } }}>
                    {t.label}
                  </Badge>
                ) : (
                  t.label
                )
              }
            />
          ))}
        </Tabs>
        <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ p: 2 }}>
          <TextField
            size="small"
            placeholder="Search name or email"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(0);
            }}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchRoundedIcon fontSize="small" />
                  </InputAdornment>
                ),
              },
            }}
            sx={{ flex: 1, minWidth: 220 }}
          />
          <TextField
            select
            size="small"
            label="Entity"
            value={entityId}
            onChange={(e) => {
              setEntityId(e.target.value);
              setPage(0);
            }}
            sx={{ minWidth: 240 }}
          >
            <MenuItem value="">All entities</MenuItem>
            {entityOptions.map(({ entity, depth }) => (
              <MenuItem key={entity.id} value={entity.id} sx={{ pl: 2 + depth * 2 }}>
                {entity.name}
              </MenuItem>
            ))}
          </TextField>
          <TextField
            select
            size="small"
            label="Role"
            value={roleName}
            onChange={(e) => {
              setRoleName(e.target.value);
              setPage(0);
            }}
            sx={{ minWidth: 200 }}
          >
            <MenuItem value="">All roles</MenuItem>
            {(roles.data ?? []).map((r) => (
              <MenuItem key={r.id} value={r.name}>
                {r.displayName ?? r.name}
              </MenuItem>
            ))}
          </TextField>
        </Stack>

        {users.isFetching && <LinearProgress />}
        {users.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {users.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>User</TableCell>
                <TableCell>Entity</TableCell>
                <TableCell>Roles</TableCell>
                <TableCell>Sign-in</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Last sign-in</TableCell>
                {canManage && <TableCell align="right" />}
              </TableRow>
            </TableHead>
            <TableBody>
              {(users.data?.content ?? []).map((user) => (
                <TableRow key={user.id} hover>
                  <TableCell>
                    <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
                      <Avatar src={user.imageUrl ?? undefined} sx={{ width: 32, height: 32, fontSize: 13 }}>
                        {fullName(user).slice(0, 1).toUpperCase()}
                      </Avatar>
                      <Stack sx={{ minWidth: 0 }}>
                        <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap>
                          {fullName(user)}
                        </Typography>
                        <Typography variant="caption" color="text.secondary" noWrap>
                          {user.email}
                        </Typography>
                      </Stack>
                    </Stack>
                  </TableCell>
                  <TableCell>
                    {user.entity?.name ?? (
                      <Typography variant="caption" color="text.secondary">
                        Not assigned
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>
                    <Stack direction="row" sx={{ flexWrap: "wrap", gap: 0.5 }}>
                      {user.roleNames.length ? (
                        user.roleNames.map((r) => (
                          <Chip key={r} size="small" variant="outlined" label={roleLabel[r] ?? r} />
                        ))
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          No roles
                        </Typography>
                      )}
                    </Stack>
                  </TableCell>
                  <TableCell>
                    <Typography variant="caption">
                      {(user.authProviders ?? []).map((p) => AUTH_PROVIDER_LABELS[p]).join(", ") || "—"}
                    </Typography>
                    <ProvisioningChip status={provisioning.data?.[user.id]} />
                  </TableCell>
                  <TableCell>
                    <Chip size="small" color={STATUS_COLOR[user.status]} label={USER_STATUS_LABELS[user.status]} />
                  </TableCell>
                  <TableCell>
                    <Typography variant="caption" color="text.secondary">
                      {user.lastLogin ? new Date(user.lastLogin).toLocaleString() : "Never"}
                    </Typography>
                  </TableCell>
                  {canManage && (
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      {user.status === "ACCESS_REQUEST" && (
                        <Button size="small" onClick={() => setEditing(user)} disabled={!lookupsReady}>
                          Review
                        </Button>
                      )}
                      <IconButton size="small" onClick={(e) => setMenu({ anchor: e.currentTarget, user })}>
                        <MoreVertRoundedIcon fontSize="small" />
                      </IconButton>
                    </TableCell>
                  )}
                </TableRow>
              ))}
              {users.data && users.data.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>
                    <Typography variant="body2" color="text.secondary" sx={{ py: 3, textAlign: "center" }}>
                      No users match these filters.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={users.data?.totalElements ?? 0}
          page={page}
          rowsPerPage={size}
          onPageChange={(_, p) => setPage(p)}
          onRowsPerPageChange={(e) => {
            setSize(parseInt(e.target.value, 10));
            setPage(0);
          }}
          rowsPerPageOptions={[10, 25, 50, 100]}
        />
      </Card>

      <Menu anchorEl={menu?.anchor} open={!!menu} onClose={closeMenu}>
        {target && (
          <MenuItem
            disabled={!lookupsReady}
            onClick={() => {
              closeMenu();
              setEditing(target);
            }}
          >
            <ListItemIcon>
              <ManageAccountsRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Edit profile & access</ListItemText>
          </MenuItem>
        )}
        {target && target.status !== "ACTIVE" && (
          <MenuItem
            onClick={() => {
              closeMenu();
              const request = target.status === "ACCESS_REQUEST";
              setConfirm({
                title: `${request ? "Approve" : "Activate"} ${fullName(target)}?`,
                message: request
                  ? "They can sign in straight away and are emailed. Make sure their entity and roles are set first."
                  : "They can sign in again with their existing access.",
                confirmLabel: request ? "Approve" : "Activate",
                onConfirm: () => act("activate", target),
              });
            }}
          >
            <ListItemIcon>
              <HowToRegRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>{target.status === "ACCESS_REQUEST" ? "Approve access" : "Activate"}</ListItemText>
          </MenuItem>
        )}
        {target && provisioning.data?.[target.id]?.status === "FAILED" && (
          <MenuItem
            onClick={() => {
              closeMenu();
              void act("retryProvisioning", target);
            }}
          >
            <ListItemIcon>
              <ReplayRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Retry account set-up</ListItemText>
          </MenuItem>
        )}
        {target && (target.status === "ACTIVE" || target.status === "PENDING_ACTIVATION") && (
          <MenuItem
            onClick={() => {
              closeMenu();
              setConfirm({
                title: `Resend the invitation to ${fullName(target)}?`,
                message: "They are emailed a new link to set their password. Earlier links keep working until they expire.",
                confirmLabel: "Resend",
                onConfirm: () => act("resendInvitation", target),
              });
            }}
          >
            <ListItemIcon>
              <ForwardToInboxRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Resend invitation</ListItemText>
          </MenuItem>
        )}
        {target && target.status === "ACTIVE" && (
          <MenuItem
            onClick={() => {
              closeMenu();
              setConfirm({
                title: `Send ${fullName(target)} a password reset?`,
                message:
                  "They are emailed a link to choose a new password; their current password works until they do. People who sign in with their organisation's SSO don't need this.",
                confirmLabel: "Send link",
                onConfirm: () => act("resetPassword", target),
              });
            }}
          >
            <ListItemIcon>
              <LockResetRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Send password reset</ListItemText>
          </MenuItem>
        )}
        {target && target.status !== "DEACTIVATED" && (
          <MenuItem
            onClick={() => {
              closeMenu();
              setConfirm({
                title: `Deactivate ${fullName(target)}?`,
                message: "They can no longer sign in. Their account and history are kept and can be reactivated.",
                confirmLabel: "Deactivate",
                destructive: true,
                onConfirm: () => act("deactivate", target),
              });
            }}
            sx={{ color: "error.main" }}
          >
            <ListItemIcon>
              <BlockRoundedIcon fontSize="small" color="error" />
            </ListItemIcon>
            <ListItemText>{target.status === "ACCESS_REQUEST" ? "Decline" : "Deactivate"}</ListItemText>
          </MenuItem>
        )}
      </Menu>

      {lookupsReady && (
        <>
          {inviteOpen && (
            <InviteUserDialog
              open={inviteOpen}
              roles={roles.data!}
              entities={entities.data!}
              onClose={() => setInviteOpen(false)}
              onCreated={() => setInviteOpen(false)}
            />
          )}
          {editing && (
            <UserAccessDialog
              key={editing.id}
              user={editing}
              roles={roles.data!}
              entities={entities.data!}
              catalog={catalog.data!}
              onClose={() => setEditing(null)}
              onSaved={() => {}}
            />
          )}
        </>
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}

/** The user's set-up in the connected systems while it is pending or failed; nothing once done. */
function ProvisioningChip({ status }: { status?: ProvisioningStatus }) {
  if (!status || status.status === "DONE") return null;
  // the system that isn't done: Keycloak (sign-in) or KoboToolbox (data collector links)
  const [system, target] =
    (Object.entries(status.targets) as [ProvisioningTarget, NonNullable<ProvisioningStatus["targets"][ProvisioningTarget]>][])
      .find(([, t]) => t.status === status.status) ?? [];
  const systemName = system === "KOBO" ? "KoboToolbox" : "Keycloak";
  const failed = status.status === "FAILED";
  const retrying = !failed && (target?.attempts ?? 0) > 0;
  const title = failed
    ? `Set-up in ${systemName} failed after ${target?.attempts ?? 0} attempts: ${target?.lastError ?? "unknown error"}. Use "Retry account set-up".`
    : retrying
      ? `${systemName} didn't respond (${target?.lastError ?? "unknown error"}); retrying${
          target?.nextAttemptAt ? ` at ${new Date(target.nextAttemptAt).toLocaleTimeString()}` : ""
        }.`
      : `Setting up the account in ${systemName}.`;
  return (
    <Tooltip title={title}>
      <Chip
        size="small"
        color={failed ? "error" : retrying ? "warning" : "default"}
        variant={failed ? "filled" : "outlined"}
        label={failed ? "Set-up failed" : retrying ? "Set-up retrying" : "Setting up"}
        sx={{ ml: 0.5 }}
      />
    </Tooltip>
  );
}
