import { AppShell } from "@/components/layout/AppShell";
import { DashboardFiltersProvider } from "@/lib/dashboard/filters";

export default function MainLayout({ children }: { children: React.ReactNode }) {
  return (
    <DashboardFiltersProvider>
      <AppShell>{children}</AppShell>
    </DashboardFiltersProvider>
  );
}
