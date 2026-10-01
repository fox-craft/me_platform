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
import { useSaveProgram, useUserOptions } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import { PROJECT_STATUS_LABELS, type Program, type ProgramRequest, type ProjectStatus } from "@/types/framework";

const toNumber = (v: string): number | null => (v.trim() === "" ? null : Number(v));

/** Create or edit a program. Mounted per open, so the form starts from `program`. */
export function ProgramFormDialog({ program, onClose }: { program: Program | null; onClose: () => void }) {
  const save = useSaveProgram();
  const users = useUserOptions();
  const [form, setForm] = React.useState<ProgramRequest>(() => ({
    code: program?.code ?? "",
    name: program?.name ?? "",
    summary: program?.summary ?? "",
    ownerEntityId: program?.ownerEntityId ?? null,
    currency: program?.currency ?? (program ? null : "USD"),
    startYear: program?.startYear ?? null,
    endYear: program?.endYear ?? null,
    budget: program?.budget ?? null,
    status: program?.status ?? (program ? null : "PLANNED"),
    managerId: program?.manager?.id ?? null,
    areas: program?.areas ?? null,
  }));
  const set = <K extends keyof ProgramRequest>(key: K, value: ProgramRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  // the current manager stays listed even when the caller can't pick among that user's entity
  const managers = [
    ...(users.data ?? []),
    ...(program?.manager && !(users.data ?? []).some((u) => u.id === program.manager!.id) ? [program.manager] : []),
  ];
  const currencyValid = !form.currency || /^[A-Z]{3}$/.test(form.currency);
  const validYear = (y?: number | null) => y == null || (Number.isInteger(y) && y >= 1900 && y <= 2200);
  const yearsInvalid = form.startYear != null && form.endYear != null && form.endYear < form.startYear;
  const invalid =
    !form.code.trim() ||
    !form.name.trim() ||
    !currencyValid ||
    !validYear(form.startYear) ||
    !validYear(form.endYear) ||
    yearsInvalid ||
    (form.budget ?? 0) < 0;

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>{program ? `Edit ${program.code}` : "New program"}</DialogTitle>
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
            label="Summary / theme"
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
              renderInput={(params) => <TextField {...params} label="Program manager" />}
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
              helperText="3-letter code, e.g. USD."
              sx={{ minWidth: 160 }}
            />
            <TextField
              type="number"
              label="Total grant value"
              value={form.budget ?? ""}
              onChange={(e) => set("budget", toNumber(e.target.value))}
              helperText="Leave empty to use the sum of its projects' budgets."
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
          <Divider />
          <Typography variant="subtitle2">Where the program works</Typography>
          <Typography variant="caption" color="text.secondary" sx={{ mt: "-8px !important" }}>
            Leave empty to show the areas of its projects.
          </Typography>
          <AdminAreasField value={form.areas} onChange={(areas) => set("areas", areas)} />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          disabled={save.isPending || invalid}
          onClick={() => save.mutate({ id: program?.id, body: form }, { onSuccess: onClose })}
        >
          {save.isPending ? "Saving…" : program ? "Save changes" : "Create program"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
