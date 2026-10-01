"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Divider,
  InputAdornment,
  MenuItem,
  Slider,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import { money } from "./shared";
import { AdminAreasField } from "@/components/geo/AdminAreasField";
import { useSaveActivity, useUserOptions } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import { ACTIVITY_STATUS_LABELS, type Activity, type ActivityRequest, type ActivityStatus } from "@/types/framework";

const toNumber = (v: string): number | null => (v.trim() === "" ? null : Number(v));

/**
 * Create or edit an activity: budget, actual spend and % done. Shows the expense the
 * progress justifies (budget × % done) next to what was spent.
 */
export function ActivityFormDialog({
  projectId,
  currency,
  activity,
  onClose,
}: {
  projectId: string;
  currency?: string | null;
  activity: Activity | null;
  onClose: () => void;
}) {
  const save = useSaveActivity(projectId);
  const [form, setForm] = React.useState<ActivityRequest>(() => ({
    code: activity?.code ?? "",
    name: activity?.name ?? "",
    description: activity?.description ?? "",
    lead: activity?.lead ?? "",
    startDate: activity?.startDate ?? null,
    endDate: activity?.endDate ?? null,
    budget: activity?.budget ?? null,
    spent: activity?.spent ?? null,
    progress: activity?.progress ?? 0,
    // null lets the backend derive it from progress
    status: activity?.status ?? null,
    assignedStaffIds: (activity?.assignedStaff ?? []).map((u) => u.id),
    areas: activity?.areas ?? null,
  }));
  const users = useUserOptions();
  // staff already assigned stay listed even when the caller can't pick among their entity
  const staffOptions = [
    ...(users.data ?? []),
    ...(activity?.assignedStaff ?? []).filter((s) => !(users.data ?? []).some((u) => u.id === s.id)),
  ];
  const set = <K extends keyof ActivityRequest>(key: K, value: ActivityRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  const earned = form.budget != null ? (form.budget * form.progress) / 100 : null;
  const variance = earned != null && form.spent != null ? earned - form.spent : null;
  const datesInvalid = !!form.startDate && !!form.endDate && form.endDate < form.startDate;
  const invalid = !form.name.trim() || datesInvalid || (form.budget ?? 0) < 0 || (form.spent ?? 0) < 0;

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>{activity ? `Edit activity` : "New activity"}</DialogTitle>
      <DialogContent dividers>
        <Stack spacing={2}>
          {save.error && <Alert severity="error">{errorMessage(save.error)}</Alert>}
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              label="Code"
              value={form.code}
              onChange={(e) => set("code", e.target.value)}
              placeholder="A1.2"
              sx={{ minWidth: 120 }}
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
            label="Description"
            value={form.description}
            onChange={(e) => set("description", e.target.value)}
            multiline
            minRows={2}
            fullWidth
          />
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField label="Lead" value={form.lead} onChange={(e) => set("lead", e.target.value)} fullWidth />
            <TextField
              select
              label="Status"
              value={form.status ?? ""}
              onChange={(e) => set("status", (e.target.value || null) as ActivityStatus | null)}
              helperText="Automatic follows the progress."
              fullWidth
            >
              <MenuItem value="">
                <em>Automatic</em>
              </MenuItem>
              {Object.entries(ACTIVITY_STATUS_LABELS).map(([v, l]) => (
                <MenuItem key={v} value={v}>
                  {l}
                </MenuItem>
              ))}
            </TextField>
          </Stack>
          <Autocomplete
            multiple
            options={staffOptions}
            loading={users.isLoading}
            value={staffOptions.filter((u) => form.assignedStaffIds?.includes(u.id))}
            onChange={(_, picked) =>
              set(
                "assignedStaffIds",
                picked.map((u) => u.id),
              )
            }
            getOptionLabel={(u) => u.name}
            getOptionKey={(u) => u.id}
            isOptionEqualToValue={(a, b) => a.id === b.id}
            renderInput={(params) => (
              <TextField {...params} label="Assigned staff" helperText="The platform users working on this activity." />
            )}
          />
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              type="date"
              label="Start date"
              value={form.startDate ?? ""}
              onChange={(e) => set("startDate", e.target.value || null)}
              slotProps={{ inputLabel: { shrink: true } }}
              fullWidth
            />
            <TextField
              type="date"
              label="End date"
              value={form.endDate ?? ""}
              onChange={(e) => set("endDate", e.target.value || null)}
              error={datesInvalid}
              helperText={datesInvalid ? "Before the start date" : " "}
              slotProps={{ inputLabel: { shrink: true } }}
              fullWidth
            />
          </Stack>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
            <TextField
              type="number"
              label="Budget"
              value={form.budget ?? ""}
              onChange={(e) => set("budget", toNumber(e.target.value))}
              helperText="The initial budget."
              slotProps={{
                htmlInput: { min: 0, step: "any" },
                input: currency ? { startAdornment: <InputAdornment position="start">{currency}</InputAdornment> } : {},
              }}
              fullWidth
            />
            <TextField
              type="number"
              label="Spent"
              value={form.spent ?? ""}
              onChange={(e) => set("spent", toNumber(e.target.value))}
              helperText="Actual expenses so far."
              slotProps={{
                htmlInput: { min: 0, step: "any" },
                input: currency ? { startAdornment: <InputAdornment position="start">{currency}</InputAdornment> } : {},
              }}
              fullWidth
            />
          </Stack>
          <Box sx={{ px: 1 }}>
            <Typography variant="body2" gutterBottom>
              Progress: <strong>{form.progress}%</strong>
            </Typography>
            <Slider
              value={form.progress}
              onChange={(_, v) => set("progress", v as number)}
              step={5}
              marks
              min={0}
              max={100}
              valueLabelDisplay="auto"
              disabled={form.status === "COMPLETED"}
            />
          </Box>
          {earned != null && (
            <Alert severity={variance != null && variance < 0 ? "warning" : "info"} variant="outlined">
              {form.progress}% done justifies {money(earned, currency)} of the {money(form.budget, currency)} budget
              {form.spent != null &&
                (variance! < 0
                  ? `; spending is ${money(-variance!, currency)} ahead of progress.`
                  : `; ${money(variance, currency)} under what the progress justifies.`)}
            </Alert>
          )}
          <Divider />
          <Typography variant="subtitle2">Where the activity takes place</Typography>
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
          onClick={() =>
            save.mutate(
              { id: activity?.id, body: { ...form, progress: form.status === "COMPLETED" ? 100 : form.progress } },
              { onSuccess: onClose },
            )
          }
        >
          {save.isPending ? "Saving…" : activity ? "Save changes" : "Add activity"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
