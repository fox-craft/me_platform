"use client";

import * as React from "react";
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle, Stack, TextField } from "@mui/material";
import { OwnerEntityField } from "./shared";
import { useSaveProgram } from "@/lib/framework/queries";
import { errorMessage } from "@/lib/notify";
import type { Program, ProgramRequest } from "@/types/framework";

/** Create or edit a program. Mounted per open, so the form starts from `program`. */
export function ProgramFormDialog({ program, onClose }: { program: Program | null; onClose: () => void }) {
  const save = useSaveProgram();
  const [form, setForm] = React.useState<ProgramRequest>(() => ({
    code: program?.code ?? "",
    name: program?.name ?? "",
    summary: program?.summary ?? "",
    ownerEntityId: program?.ownerEntityId ?? null,
  }));
  const set = <K extends keyof ProgramRequest>(key: K, value: ProgramRequest[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  return (
    <Dialog open onClose={save.isPending ? undefined : onClose} maxWidth="sm" fullWidth>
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
          <OwnerEntityField value={form.ownerEntityId} onChange={(id) => set("ownerEntityId", id)} />
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={save.isPending}>
          Cancel
        </Button>
        <Button
          variant="contained"
          disabled={save.isPending || !form.code.trim() || !form.name.trim()}
          onClick={() => save.mutate({ id: program?.id, body: form }, { onSuccess: onClose })}
        >
          {save.isPending ? "Saving…" : program ? "Save changes" : "Create program"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
