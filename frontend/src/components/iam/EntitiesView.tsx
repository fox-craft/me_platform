"use client";

import * as React from "react";
import Link from "next/link";
import {
  Alert,
  Box,
  Button,
  Card,
  Chip,
  IconButton,
  LinearProgress,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Typography,
} from "@mui/material";
import { CountryName } from "@/components/geo/CountryFlag";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import MoreVertRoundedIcon from "@mui/icons-material/MoreVertRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import SubdirectoryArrowRightRoundedIcon from "@mui/icons-material/SubdirectoryArrowRightRounded";
import PeopleAltRoundedIcon from "@mui/icons-material/PeopleAltRounded";
import BlockRoundedIcon from "@mui/icons-material/BlockRounded";
import CheckCircleOutlineRoundedIcon from "@mui/icons-material/CheckCircleOutlineRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { EntityFormDialog } from "./EntityFormDialog";
import { entityRows, useEntityAction, useEntityTree } from "@/lib/iam/queries";
import { usePermissions } from "@/lib/permissions";
import { ENTITY_TYPE_LABELS, type Entity } from "@/types/iam";

const TYPE_COLOR: Record<string, "primary" | "secondary" | "default" | "info"> = {
  PARENT: "secondary",
  MEMBER: "default",
  PARTNER: "info",
  DONOR: "primary",
};

/**
 * Tenants as a tree under the root organisation. Users of an entity see its data and its
 * sub-entities'; partner and donor entities are linked to projects to see theirs.
 */
export function EntitiesView() {
  const { has } = usePermissions();
  const canManage = has("tenants:manage");
  const tree = useEntityTree();
  // the same cached tree, as indented rows
  const rowsQuery = useEntityTree({ select: entityRows });
  const rows = rowsQuery.data ?? [];
  const entityAction = useEntityAction();
  const [form, setForm] = React.useState<{ open: boolean; entity: Entity | null; parentId?: string | null }>({
    open: false,
    entity: null,
  });
  const [menu, setMenu] = React.useState<{ anchor: HTMLElement; entity: Entity } | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  // errors are shown by the mutation; swallow them so the confirm dialog just closes
  const act = (action: "activate" | "deactivate" | "delete", entity: Entity) =>
    entityAction.mutateAsync({ action, entity }).catch(() => {});

  const target = menu?.entity;
  const closeMenu = () => setMenu(null);

  return (
    <>
      <PageHeader
        title="Entities"
        description="The organisation, its offices, partners and donors. Every user belongs to one entity and sees the data of that entity and the entities under it."
        action={
          canManage && (
            <Button
              variant="contained"
              startIcon={<AddRoundedIcon />}
              onClick={() => setForm({ open: true, entity: null })}
            >
              New entity
            </Button>
          )
        }
      />
      {tree.error && (
        <Alert severity="error" sx={{ mb: 2 }}>
          {tree.error.message}
        </Alert>
      )}
      <Card>
        {tree.isFetching && <LinearProgress />}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Entity</TableCell>
                <TableCell>Type</TableCell>
                <TableCell>Country / scope</TableCell>
                <TableCell>Contact</TableCell>
                <TableCell>Status</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {rows.map(({ entity, depth }) => (
                <TableRow key={entity.id} hover>
                  <TableCell>
                    <Stack direction="row" spacing={1} sx={{ alignItems: "center", pl: depth * 3 }}>
                      {depth > 0 && <SubdirectoryArrowRightRoundedIcon fontSize="small" color="disabled" />}
                      <Box>
                        <Typography variant="body2" sx={{ fontWeight: 600 }}>
                          {entity.name}
                        </Typography>
                        {entity.abbrev && (
                          <Typography variant="caption" color="text.secondary">
                            {entity.abbrev}
                          </Typography>
                        )}
                      </Box>
                    </Stack>
                  </TableCell>
                  <TableCell>
                    <Chip
                      size="small"
                      label={ENTITY_TYPE_LABELS[entity.type]}
                      color={TYPE_COLOR[entity.type]}
                      variant="outlined"
                    />
                  </TableCell>
                  <TableCell>{entity.country ? <CountryName name={entity.country} /> : "—"}</TableCell>
                  <TableCell>{entity.contactEmail || "—"}</TableCell>
                  <TableCell>
                    <Chip
                      size="small"
                      label={entity.status === "ACTIVE" ? "Active" : "Inactive"}
                      color={entity.status === "ACTIVE" ? "success" : "default"}
                      variant={entity.status === "ACTIVE" ? "filled" : "outlined"}
                    />
                  </TableCell>
                  <TableCell align="right">
                    <IconButton size="small" onClick={(e) => setMenu({ anchor: e.currentTarget, entity })}>
                      <MoreVertRoundedIcon fontSize="small" />
                    </IconButton>
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </TableContainer>
      </Card>

      <Menu anchorEl={menu?.anchor} open={!!menu} onClose={closeMenu}>
        {target && (
          <MenuItem component={Link} href={`/admin/iam/users?entityId=${target.id}`} onClick={closeMenu}>
            <ListItemIcon>
              <PeopleAltRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>View users</ListItemText>
          </MenuItem>
        )}
        {target && canManage && (
          <MenuItem
            onClick={() => {
              closeMenu();
              setForm({ open: true, entity: target });
            }}
          >
            <ListItemIcon>
              <EditRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Edit</ListItemText>
          </MenuItem>
        )}
        {target && canManage && (
          <MenuItem
            onClick={() => {
              closeMenu();
              setForm({ open: true, entity: null, parentId: target.id });
            }}
          >
            <ListItemIcon>
              <AddRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Add sub-entity</ListItemText>
          </MenuItem>
        )}
        {target && canManage && target.type !== "PARENT" && (
          <MenuItem
            onClick={() => {
              closeMenu();
              const active = target.status === "ACTIVE";
              setConfirm({
                title: `${active ? "Deactivate" : "Activate"} ${target.name}?`,
                message: active
                  ? "The entity is kept, with its users and data, but marked inactive."
                  : "The entity becomes active again.",
                confirmLabel: active ? "Deactivate" : "Activate",
                destructive: active,
                onConfirm: () => act(active ? "deactivate" : "activate", target),
              });
            }}
          >
            <ListItemIcon>
              {target.status === "ACTIVE" ? (
                <BlockRoundedIcon fontSize="small" />
              ) : (
                <CheckCircleOutlineRoundedIcon fontSize="small" />
              )}
            </ListItemIcon>
            <ListItemText>{target.status === "ACTIVE" ? "Deactivate" : "Activate"}</ListItemText>
          </MenuItem>
        )}
        {target && canManage && target.type !== "PARENT" && (
          <MenuItem
            onClick={() => {
              closeMenu();
              setConfirm({
                title: `Delete ${target.name}?`,
                message: "Only possible when the entity has no users and no sub-entities. Otherwise deactivate it.",
                confirmLabel: "Delete",
                destructive: true,
                onConfirm: () => act("delete", target),
              });
            }}
            sx={{ color: "error.main" }}
          >
            <ListItemIcon>
              <DeleteOutlineRoundedIcon fontSize="small" color="error" />
            </ListItemIcon>
            <ListItemText>Delete</ListItemText>
          </MenuItem>
        )}
      </Menu>

      {form.open && (
        <EntityFormDialog
          key={form.entity?.id ?? `new-${form.parentId ?? ""}`}
          open={form.open}
          entity={form.entity}
          defaultParentId={form.parentId}
          tree={tree.data ?? []}
          onClose={() => setForm({ open: false, entity: null })}
          onSaved={() => setForm({ open: false, entity: null })}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}
