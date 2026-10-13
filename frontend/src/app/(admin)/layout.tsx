import type { Metadata } from "next";
import { AppShell } from "@/components/layout/AppShell";
import { DashboardFiltersProvider } from "@/lib/dashboard/filters";

/** Default for the pages below; each page sets its own title and description. */
export const metadata: Metadata = {
  title: "Administration",
  description: "Manage the M&E framework, forms, users, roles and organisations.",
};

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  // the data pages (outcomes) filter with the dashboards' filter controls
  return (
    <DashboardFiltersProvider>
      <AppShell>{children}</AppShell>
    </DashboardFiltersProvider>
  );
}
