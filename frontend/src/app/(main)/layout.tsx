import type { Metadata } from "next";
import { AppShell } from "@/components/layout/AppShell";
import { DashboardFiltersProvider } from "@/lib/dashboard/filters";

/** Default for the pages below; each page sets its own title and description. */
export const metadata: Metadata = {
  title: { absolute: "Integrated Data Collection and M&E System" },
  description: "Dashboards, KPI data and maps for the organisation's monitoring & evaluation.",
};

export default function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <DashboardFiltersProvider>
      <AppShell>{children}</AppShell>
    </DashboardFiltersProvider>
  );
}
