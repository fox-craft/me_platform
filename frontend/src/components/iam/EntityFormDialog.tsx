"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  Stack,
  TextField,
} from "@mui/material";
import { CountrySelect } from "@/components/geo/CountrySelect";
import { flattenTree } from "@/lib/iam/api";
import { useSaveEntity } from "@/lib/iam/queries";
import { errorMessage } from "@/lib/notify";
import { ENTITY_TYPE_LABELS, type Entity, type EntityRequest, type EntityType } from "@/types/iam";

/** Create a tenant under a parent, or edit one (a new parent moves it). */
export function EntityFormDialog({
  open,
  entity,
  defaultParentId,
  tree,
  onClose,
  onSaved,
}: {
  open: boolean;
  entity: Entity | null;
  defaultParentId?: string | null;
  tree: Entity[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const saveEntity = useSaveEntity();
  const isRoot = entity?.type === "PARENT";
  // mounted per open (keyed by the entity), so state starts from the props
  const [form, setForm] = React.useState<EntityRequest>(() =>
    entity
      ? {
          name: entity.name,
          abbrev: entity.abbrev ?? "",
          type: entity.type,
          parentId: entity.parentId ?? null,
          description: entity.description ?? "",
          contactEmail: entity.contactEmail ?? "",
          country: entity.country ?? "",
        }
      : { name: "", abbrev: "", type: "PARTNER", parentId: defaultParentId ?? tree[0]?.id ?? null },
  );
  const saving = saveEntity.isPending;
  const error = saveEntity.error ? errorMessage(saveEntity.error) : null;

  // an entity can't move under itself or its own sub-entities
  const parentOptions = React.useMemo(() => {
    const rows = flattenTree(tree);
    if (!entity) return rows;
    const excluded = new Set(flattenTree([findNode(tree, entity.id) ?? entity]).map((r) => r.entity.id));
    return rows.filter((r) => !excluded.has(r.entity.id));
  }, [tree, entity]);

  const set = <K extends keyof EntityRequest>(key: K, value: EntityRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  function save() {
    saveEntity.mutate({ id: entity?.id, body: form }, { onSuccess: onSaved });
  }

  return (
    <Dialog open={open} onClose={saving ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{entity ? `Edit ${entity.name}` : "New entity"}</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {error && <Alert severity="error">{error}</Alert>}
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Name"
              value={form.name}
              onChange={(e) => set("name", e.target.value)}
              required
              fullWidth
            />
            <TextField
              label="Abbreviation"
              value={form.abbrev ?? ""}
              onChange={(e) => set("abbrev", e.target.value)}
              sx={{ minWidth: 160 }}
            />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              select
              label="Type"
              value={form.type}
              onChange={(e) => set("type", e.target.value as EntityType)}
              disabled={isRoot}
              fullWidth
            >
              {Object.entries(ENTITY_TYPE_LABELS)
                .filter(([value]) => isRoot || value !== "PARENT")
                .map(([value, label]) => (
                  <MenuItem key={value} value={value}>
                    {label}
                  </MenuItem>
                ))}
            </TextField>
            {!isRoot && (
              <TextField
                select
                label="Parent"
                value={form.parentId ?? ""}
                onChange={(e) => set("parentId", e.target.value || null)}
                helperText="Users of the parent see this entity's data."
                fullWidth
              >
                {parentOptions.map(({ entity: e, depth }) => (
                  <MenuItem key={e.id} value={e.id} sx={{ pl: 2 + depth * 2 }}>
                    {e.name}
                  </MenuItem>
                ))}
              </TextField>
            )}
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <CountrySelect
              label="Country / scope"
              value={form.country ?? ""}
              onChange={(country) => set("country", country)}
              freeSolo
            />
            <TextField
              label="Contact email"
              type="email"
              value={form.contactEmail ?? ""}
              onChange={(e) => set("contactEmail", e.target.value)}
              fullWidth
            />
          </Stack>
          <TextField
            label="Description"
            value={form.description ?? ""}
            onChange={(e) => set("description", e.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={saving}>
          Cancel
        </Button>
        <Button variant="contained" onClick={save} disabled={saving || !form.name}>
          {saving ? "Saving…" : entity ? "Save changes" : "Create entity"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

function findNode(nodes: Entity[], id: string): Entity | undefined {
  for (const node of nodes) {
    if (node.id === id) return node;
    const child = findNode(node.children ?? [], id);
    if (child) return child;
  }
  return undefined;
}
