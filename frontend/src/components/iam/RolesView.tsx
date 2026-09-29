"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Card,
  Chip,
  IconButton,
  LinearProgress,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import RestartAltRoundedIcon from "@mui/icons-material/RestartAltRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { RoleFormDialog } from "./RoleFormDialog";
import { usePermissionCatalog, useRoleAction, useRoles } from "@/lib/iam/queries";
import { usePermissions } from "@/lib/permissions";
import { DATA_SCOPE_LABELS, type Role } from "@/types/iam";

/** Roles: their default permissions, data scope and privacy restrictions. */
export function RolesView() {
  const { has } = usePermissions();
  const canManage = has("roles:manage");
  const roles = useRoles();
  const catalog = usePermissionCatalog();
  const roleAction = useRoleAction();
  const [editing, setEditing] = React.useState<Role | null>(null);
  const [formOpen, setFormOpen] = React.useState(false);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  function openForm(role: Role | null) {
    setEditing(role);
    setFormOpen(true);
  }

  // errors are shown by the mutation; swallow them so the confirm dialog just closes
  const act = (action: "reset" | "delete", role: Role) => roleAction.mutateAsync({ action, role }).catch(() => {});

  return (
    <>
      <PageHeader
        title="Roles"
        description="Each role carries default permissions, a data scope and privacy restrictions. Users can get extra or fewer permissions individually."
        action={
          canManage && (
            <Button
              variant="contained"
              startIcon={<AddRoundedIcon />}
              onClick={() => openForm(null)}
              disabled={!catalog.data}
            >
              New role
            </Button>
          )
        }
      />
      {roles.error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {roles.error.message}
        </Alert>
      )}
      <Card>
        {roles.isFetching && <LinearProgress />}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Role</TableCell>
                <TableCell>Data scope</TableCell>
                <TableCell>Restrictions</TableCell>
                <TableCell align="right">Permissions</TableCell>
                <TableCell align="right">Users</TableCell>
                {canManage && <TableCell align="right" />}
              </TableRow>
            </TableHead>
            <TableBody>
              {(roles.data ?? []).map((role) => (
                <TableRow key={role.id} hover>
                  <TableCell sx={{ maxWidth: 380 }}>
                    <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                      <Typography variant="body2" sx={{ fontWeight: 600 }}>
                        {role.displayName ?? role.name}
                      </Typography>
                      {role.system && <Chip label="Built-in" size="small" variant="outlined" />}
                    </Stack>
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      component="div"
                      sx={{ fontFamily: "monospace" }}
                    >
                      {role.name}
                    </Typography>
                    {role.description && (
                      <Typography variant="caption" color="text.secondary" component="div">
                        {role.description}
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>{role.dataScope ? DATA_SCOPE_LABELS[role.dataScope] : "—"}</TableCell>
                  <TableCell>
                    <Stack direction="row" spacing={0.5} sx={{ flexWrap: "wrap", gap: 0.5 }}>
                      {role.publishedOnly && <Chip size="small" label="Published only" />}
                      {role.donorKpisOnly && <Chip size="small" label="Donor KPIs" />}
                      {role.aggregatesOnly && <Chip size="small" label="Aggregates only" />}
                      {!role.publishedOnly && !role.donorKpisOnly && !role.aggregatesOnly && (
                        <Typography variant="caption" color="text.secondary">
                          None
                        </Typography>
                      )}
                    </Stack>
                  </TableCell>
                  <TableCell align="right">
                    {role.permissions.includes("*") ? (
                      <Chip size="small" color="primary" label="All" />
                    ) : (
                      role.permissions.length
                    )}
                  </TableCell>
                  <TableCell align="right">{role.userCount ?? 0}</TableCell>
                  {canManage && (
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      <Tooltip title="Edit">
                        <IconButton size="small" onClick={() => openForm(role)} disabled={!catalog.data}>
                          <EditRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      {role.system ? (
                        <Tooltip title="Reset to defaults">
                          <IconButton
                            size="small"
                            onClick={() =>
                              setConfirm({
                                title: `Reset ${role.displayName ?? role.name}?`,
                                message:
                                  "Its permissions, data scope and restrictions go back to the built-in defaults.",
                                confirmLabel: "Reset",
                                onConfirm: () => act("reset", role),
                              })
                            }
                          >
                            <RestartAltRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      ) : (
                        <Tooltip title={role.userCount ? "Reassign its users before deleting" : "Delete"}>
                          <span>
                            <IconButton
                              size="small"
                              disabled={!!role.userCount}
                              onClick={() =>
                                setConfirm({
                                  title: `Delete ${role.displayName ?? role.name}?`,
                                  message: "This cannot be undone.",
                                  confirmLabel: "Delete",
                                  destructive: true,
                                  onConfirm: () => act("delete", role),
                                })
                              }
                            >
                              <DeleteOutlineRoundedIcon fontSize="small" />
                            </IconButton>
                          </span>
                        </Tooltip>
                      )}
                    </TableCell>
                  )}
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      {catalog.data && formOpen && (
        <RoleFormDialog
          key={editing?.id ?? "new"}
          open={formOpen}
          role={editing}
          catalog={catalog.data}
          onClose={() => setFormOpen(false)}
          onSaved={() => setFormOpen(false)}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}
