"use client";

import * as React from "react";
import type { LauncherApp } from "./apps";

const LauncherContext = React.createContext<LauncherApp[]>([]);

/** Provides the platform's apps (built server-side from runtime env in the root layout). */
export function LauncherProvider({ apps, children }: { apps: LauncherApp[]; children: React.ReactNode }) {
  return <LauncherContext.Provider value={apps}>{children}</LauncherContext.Provider>;
}

export function useLauncherApps(): LauncherApp[] {
  return React.useContext(LauncherContext);
}
