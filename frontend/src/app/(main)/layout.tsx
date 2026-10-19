import type { Metadata } from "next";
import { AppShell } from "@/components/layout/AppShell";
import { DashboardFiltersProvider } from "@/lib/dashboard/filters";

/** Default for the pages below; each page sets its own title and description. */
export const metadata: Metadata = {
  title: { absolute: "IITA Data Collection and M&E Platform" },
  description: "Dashboards, KPI data and maps for IITA's monitoring & evaluation.",
};

export default function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <DashboardFiltersProvider>
      <AppShell>{children}</AppShell>
    </DashboardFiltersProvider>
  );
}
