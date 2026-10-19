"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogContentText,
  DialogTitle,
  IconButton,
  LinearProgress,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import AutorenewRoundedIcon from "@mui/icons-material/AutorenewRounded";
import { useFormCollectors, useRotateCollector, useSetCollectors } from "@/lib/forms/queries";
import { useUserOptions } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import { COLLECTOR_STATUS_LABELS, type CollectorStatus, type ProjectForm } from "@/types/forms";
import type { MinimalUser } from "@/types/framework";

const STATUS_COLOR: Record<CollectorStatus, "success" | "default" | "warning" | "error"> = {
  ACTIVE: "success",
  PENDING: "default",
  REVOKING: "warning",
  FAILED: "error",
};

/**
 * Who collects data with a form. Each data collector gets a personal link (their KoboToolbox
 * data collector), shown to them on the Forms page; removing them revokes it. They need the
 * Enumerator role (or the forms:collect permission).
 */
export function FormCollectorsDialog({ form, onClose }: { form: ProjectForm; onClose: () => void }) {
  const collectors = useFormCollectors(form.project.id, form.id);
  const users = useUserOptions();
  const save = useSetCollectors(form.project.id, form.id);
  const rotate = useRotateCollector(form.project.id, form.id);
  const [picked, setPicked] = React.useState<MinimalUser[] | null>(null);
  const current = (collectors.data ?? []).map((c) => c.user);
  const value = picked ?? current;
  const dirty = picked !== null;

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth scroll="paper">
      <DialogTitle>Data collectors · {form.name}</DialogTitle>
      <DialogContent dividers>
        <DialogContentText variant="body2" sx={{ mb: 2 }}>
          Each data collector gets a personal link to fill in this form (in the platform, Enketo or KoboCollect), and
          their submissions are recorded under their name. They need the Enumerator role.
        </DialogContentText>
        {save.error && <Alert severity="error" sx={{ mb: 2 }}>{errorMessage(save.error)}</Alert>}
        {(collectors.isLoading || save.isPending) && <LinearProgress sx={{ mb: 1 }} />}
        <Autocomplete
          multiple
          options={users.data ?? []}
          value={value}
          onChange={(_, v) => setPicked(v)}
          getOptionLabel={(u) => u.name}
          isOptionEqualToValue={(a, b) => a.id === b.id}
          loading={users.isLoading}
          filterSelectedOptions
          renderInput={(params) => <TextField {...params} label="Data collectors" placeholder="Add a user" />}
        />
        {!dirty && (collectors.data ?? []).length > 0 && (
          <Stack spacing={1} sx={{ mt: 2 }}>
            {(collectors.data ?? []).map((c) => (
              <Stack key={c.id} direction="row" spacing={1} sx={{ alignItems: "center" }}>
                <Stack sx={{ flex: 1, minWidth: 0 }}>
                  <Typography variant="body2" noWrap>{c.user.name}</Typography>
                  <Typography variant="caption" color="text.secondary" noWrap>
                    {c.status === "FAILED" && c.lastError ? c.lastError : c.email}
                  </Typography>
                </Stack>
                <Chip size="small" color={STATUS_COLOR[c.status]} label={COLLECTOR_STATUS_LABELS[c.status]} />
                <Tooltip title="New link (the old one stops working)">
                  <span>
                    <IconButton size="small" disabled={c.status !== "ACTIVE" || rotate.isPending} onClick={() => rotate.mutate(c)}>
                      <AutorenewRoundedIcon fontSize="small" />
                    </IconButton>
                  </span>
                </Tooltip>
              </Stack>
            ))}
          </Stack>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          {dirty ? "Cancel" : "Close"}
        </Button>
        {dirty && (
          <Button
            variant="contained"
            disabled={save.isPending}
            onClick={() => save.mutate(value.map((u) => u.id), { onSuccess: () => setPicked(null) })}
          >
            Save
          </Button>
        )}
      </DialogActions>
    </Dialog>
  );
}
