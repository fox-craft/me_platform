"use client";

import * as React from "react";
import { Alert, Snackbar, type AlertColor } from "@mui/material";

type Notify = (message: string, severity?: AlertColor) => void;

const NotifyContext = React.createContext<Notify>(() => {});

/** App-wide toast: `const notify = useNotify(); notify("Saved")` or `notify(err.message, "error")`. */
export function NotifyProvider({ children }: { children: React.ReactNode }) {
  const [toast, setToast] = React.useState<{ message: string; severity: AlertColor; key: number } | null>(null);
  const notify = React.useCallback<Notify>(
    (message, severity = "success") => setToast({ message, severity, key: Date.now() }),
    [],
  );

  return (
    <NotifyContext.Provider value={notify}>
      {children}
      <Snackbar
        key={toast?.key}
        open={!!toast}
        autoHideDuration={toast?.severity === "error" ? 8000 : 4000}
        onClose={(_, reason) => reason !== "clickaway" && setToast(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
      >
        <Alert
          severity={toast?.severity ?? "success"}
          variant="filled"
          onClose={() => setToast(null)}
          sx={{ maxWidth: 480 }}
        >
          {toast?.message}
        </Alert>
      </Snackbar>
    </NotifyContext.Provider>
  );
}

export function useNotify(): Notify {
  return React.useContext(NotifyContext);
}

/** The message to show for a failed call. */
export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Something went wrong.";
}
