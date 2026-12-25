import type { Metadata } from "next";
import { ProjectsDashboard } from "@/components/kpi/ProjectsDashboard";

export const metadata: Metadata = {
  title: "Projects dashboard",
  description:
    "Funding, progress, coverage and KPI status across the organisation's projects.",
};

export default function ProjectsDashboardPage() {
  return <ProjectsDashboard />;
}
