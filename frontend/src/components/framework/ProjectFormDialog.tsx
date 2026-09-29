"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
} from "@mui/material";
import { OwnerEntityField } from "./shared";
import { useSaveProject } from "@/lib/framework/queries";
import { useEntityTree } from "@/lib/iam/queries";
import { flattenTree } from "@/lib/iam/api";
import { errorMessage } from "@/lib/notify";
import type { Entity } from "@/types/iam";
import type { Project, ProjectRequest } from "@/types/framework";

/** Partner/donor entities a project can be linked to, derived from the cached entity tree. */
const linkableEntities = (tree: Entity[]) =>
  flattenTree(tree)
    .map((r) => r.entity)
    .filter((e) => e.type === "PARTNER" || e.type === "DONOR");

/** Create or edit a project. Mounted per open, so the form starts from `project`. */
export function ProjectFormDialog({
  project,
  onClose,
  onCreated,
}: {
  project: Project | null;
  onClose: () => void;
  onCreated?: (project: Project) => void;
}) {
  const save = useSaveProject();
  const partners = useEntityTree({ select: linkableEntities });
  const [form, setForm] = React.useState<ProjectRequest>(() => ({
    code: project?.code ?? "",
    name: project?.name ?? "",
    summary: project?.summary ?? "",
    currency: project?.currency ?? "USD",
    ownerEntityId: project?.ownerEntityId ?? null,
    linkedEntityIds: project?.linkedEntityIds ?? [],
  }));
  const set = <K extends keyof ProjectRequest>(key: K, value: ProjectRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));
  const currencyValid = !form.currency || /^[A-Z]{3}$/.test(form.currency);

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth>
      <DialogTitle>{project ? `Edit ${project.code}` : "New project"}</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Code"
              value={form.code}
              onChange={(e) => set("code", e.target.value.toUpperCase())}
              required
              sx={{ minWidth: 160 }}
            />
            <TextField
              label="Name"
              value={form.name}
              onChange={(e) => set("name", e.target.value)}
              required
              fullWidth
            />
          </Stack>
          <TextField
            label="Summary"
            value={form.summary}
            onChange={(e) => set("summary", e.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
          <TextField
            label="Currency"
            value={form.currency ?? ""}
            onChange={(e) => set("currency", e.target.value.toUpperCase().slice(0, 3) || null)}
            error={!currencyValid}
            helperText="3-letter code for activity budgets and expenses, e.g. USD, NGN, KES."
            sx={{ maxWidth: 220 }}
          />
          <OwnerEntityField value={form.ownerEntityId} onChange={(id) => set("ownerEntityId", id)} />
          {!partners.isError && (
            <Autocomplete
              multiple
              options={partners.data ?? []}
              value={(partners.data ?? []).filter((e) => form.linkedEntityIds?.includes(e.id))}
              onChange={(_, next) =>
                set(
                  "linkedEntityIds",
                  next.map((e) => e.id),
                )
              }
              getOptionLabel={(e) => `${e.name} (${e.type === "DONOR" ? "donor" : "partner"})`}
              isOptionEqualToValue={(a, b) => a.id === b.id}
              renderInput={(params) => (
                <TextField
                  {...params}
                  label="Partners & donors"
                  helperText="Their users see this project's data (as their role allows)."
                />
              )}
            />
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          disabled={save.isPending || !form.code.trim() || !form.name.trim() || !currencyValid}
          onClick={() =>
            save.mutate(
              { id: project?.id, body: form },
              {
                onSuccess: (saved) => {
                  onClose();
                  if (!project) onCreated?.(saved);
                },
              },
            )
          }
        >
          {save.isPending ? "Saving…" : project ? "Save changes" : "Create project"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
