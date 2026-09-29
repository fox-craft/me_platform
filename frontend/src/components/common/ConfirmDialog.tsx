"use client";

import * as React from "react";
import { Button, Dialog, DialogActions, DialogContent, DialogContentText, DialogTitle } from "@mui/material";

export interface ConfirmOptions {
  title: string;
  message: React.ReactNode;
  confirmLabel?: string;
  destructive?: boolean;
  onConfirm: () => Promise<unknown> | void;
}

/** Confirmation for destructive or notable actions; keeps the dialog open while onConfirm runs. */
export function ConfirmDialog({ options, onClose }: { options: ConfirmOptions | null; onClose: () => void }) {
  const [busy, setBusy] = React.useState(false);

  async function confirm() {
    if (!options) return;
    setBusy(true);
    try {
      await options.onConfirm();
      onClose();
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={!!options} onClose={busy ? undefined : onClose} maxWidth="xs" fullWidth>
      <DialogTitle>{options?.title}</DialogTitle>
      <DialogContent>
        <DialogContentText component="div">{options?.message}</DialogContentText>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          Cancel
        </Button>
        <Button
          variant="contained"
          color={options?.destructive ? "error" : "primary"}
          onClick={confirm}
          disabled={busy}
        >
          {options?.confirmLabel ?? "Confirm"}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
