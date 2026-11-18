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
  Divider,
  InputAdornment,
  MenuItem,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { AdminAreasField } from "@/components/geo/AdminAreasField";
import { OwnerEntityField } from "./shared";
import { useProgramOptions, useSaveProject, useUserOptions } from "@/lib/framework/queries";
import { useEntityTree } from "@/lib/iam/queries";
import { flattenTree } from "@/lib/iam/api";
import { errorMessage } from "@/lib/notify";
import type { Entity } from "@/types/iam";
import { PROJECT_STATUS_LABELS, type Project, type ProjectRequest, type ProjectStatus } from "@/types/framework";

const toNumber = (v: string): number | null => (v.trim() === "" ? null : Number(v));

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
    programIds: project?.programIds ?? [],
    startYear: project?.startYear ?? null,
    endYear: project?.endYear ?? null,
    budget: project?.budget ?? null,
    status: project?.status ?? (project ? null : "PLANNED"),
    managerId: project?.manager?.id ?? null,
    areas: project?.areas ?? null,
  }));
  const programs = useProgramOptions();
  const users = useUserOptions();
  // the current manager stays listed even when the caller can't pick among that user's entity
  const managers = [
    ...(users.data ?? []),
    ...(project?.manager && !(users.data ?? []).some((u) => u.id === project.manager!.id) ? [project.manager] : []),
  ];
  const validYear = (y?: number | null) => y == null || (Number.isInteger(y) && y >= 1900 && y <= 2200);
  const yearsInvalid = form.startYear != null && form.endYear != null && form.endYear < form.startYear;
  const invalid = !validYear(form.startYear) || !validYear(form.endYear) || yearsInvalid || (form.budget ?? 0) < 0;
  const set = <K extends keyof ProjectRequest>(key: K, value: ProjectRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));
  const currencyValid = !form.currency || /^[A-Z]{3}$/.test(form.currency);

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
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
          <Autocomplete
            multiple
            options={programs.data ?? []}
            loading={programs.isLoading}
            value={(programs.data ?? []).filter((p) => form.programIds?.includes(p.id))}
            onChange={(_, next) =>
              set(
                "programIds",
                next.map((p) => p.id),
              )
            }
            getOptionLabel={(p) => `${p.code} · ${p.name}`}
            getOptionKey={(p) => p.id}
            isOptionEqualToValue={(a, b) => a.id === b.id}
            renderInput={(params) => (
              <TextField
                {...params}
                label="Programs"
                helperText="The programs this project belongs to; its indicators report under them."
              />
            )}
          />
          <TextField
            label="Summary"
            value={form.summary}
            onChange={(e) => set("summary", e.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              select
              label="Status"
              value={form.status ?? ""}
              onChange={(e) => set("status", (e.target.value || null) as ProjectStatus | null)}
              fullWidth
            >
              <MenuItem value="">
                <em>Not set</em>
              </MenuItem>
              {Object.entries(PROJECT_STATUS_LABELS).map(([v, l]) => (
                <MenuItem key={v} value={v}>
                  {l}
                </MenuItem>
              ))}
            </TextField>
            <Autocomplete
              fullWidth
              options={managers}
              loading={users.isLoading}
              value={managers.find((u) => u.id === form.managerId) ?? null}
              onChange={(_, user) => set("managerId", user?.id ?? null)}
              getOptionLabel={(u) => u.name}
              getOptionKey={(u) => u.id}
              isOptionEqualToValue={(a, b) => a.id === b.id}
              renderInput={(params) => <TextField {...params} label="Project manager" />}
            />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              type="number"
              label="Start year"
              value={form.startYear ?? ""}
              onChange={(e) => set("startYear", toNumber(e.target.value))}
              error={!validYear(form.startYear)}
              slotProps={{ htmlInput: { min: 1900, max: 2200, step: 1 } }}
              fullWidth
            />
            <TextField
              type="number"
              label="End year"
              value={form.endYear ?? ""}
              onChange={(e) => set("endYear", toNumber(e.target.value))}
              error={!validYear(form.endYear) || yearsInvalid}
              helperText={yearsInvalid ? "Before the start year" : undefined}
              slotProps={{ htmlInput: { min: 1900, max: 2200, step: 1 } }}
              fullWidth
            />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Currency"
              value={form.currency ?? ""}
              onChange={(e) => set("currency", e.target.value.toUpperCase().slice(0, 3) || null)}
              error={!currencyValid}
              helperText="3-letter code, e.g. USD, NGN, KES."
              sx={{ minWidth: 160 }}
            />
            <TextField
              type="number"
              label="Total budget"
              value={form.budget ?? ""}
              onChange={(e) => set("budget", toNumber(e.target.value))}
              helperText="The whole project's budget; activities are budgeted within it."
              slotProps={{
                htmlInput: { min: 0, step: "any" },
                input: form.currency
                  ? { startAdornment: <InputAdornment position="start">{form.currency}</InputAdornment> }
                  : {},
              }}
              fullWidth
            />
          </Stack>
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
          <Divider />
          <Typography variant="subtitle2">Where the project takes place</Typography>
          <AdminAreasField value={form.areas} onChange={(areas) => set("areas", areas)} />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          disabled={save.isPending || !form.code.trim() || !form.name.trim() || !currencyValid || invalid}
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
