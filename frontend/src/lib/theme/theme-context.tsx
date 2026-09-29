"use client";

import * as React from "react";
import type { PaletteMode } from "@mui/material";

interface ColorModeContextValue {
  mode: PaletteMode;
  toggleMode: () => void;
  setMode: (mode: PaletteMode) => void;
}

const ColorModeContext = React.createContext<ColorModeContextValue | null>(null);

const STORAGE_KEY = "iita-me-color-mode";

export function ColorModeProvider({
  children,
  initialMode = "dark",
}: {
  children: React.ReactNode;
  initialMode?: PaletteMode;
}) {
  const [mode, setModeState] = React.useState<PaletteMode>(initialMode);

  React.useEffect(() => {
    const stored = window.localStorage.getItem(STORAGE_KEY) as PaletteMode | null;
    if (stored === "light" || stored === "dark") {
      // This intentionally hydrates client-only persisted state after mount.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      setModeState(stored);
    } else if (window.matchMedia("(prefers-color-scheme: dark)").matches) {
      setModeState("dark");
    }
  }, []);

  const setMode = React.useCallback((next: PaletteMode) => {
    setModeState(next);
    window.localStorage.setItem(STORAGE_KEY, next);
  }, []);

  const toggleMode = React.useCallback(() => {
    setModeState((prev) => {
      const next = prev === "light" ? "dark" : "light";
      window.localStorage.setItem(STORAGE_KEY, next);
      return next;
    });
  }, []);

  const value = React.useMemo(() => ({ mode, toggleMode, setMode }), [mode, toggleMode, setMode]);

  return <ColorModeContext.Provider value={value}>{children}</ColorModeContext.Provider>;
}

export function useColorMode() {
  const ctx = React.useContext(ColorModeContext);
  if (!ctx) throw new Error("useColorMode must be used within a ColorModeProvider");
  return ctx;
}
