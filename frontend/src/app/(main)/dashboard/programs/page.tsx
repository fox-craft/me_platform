import type { Metadata } from "next";
import { ProgramsDashboard } from "@/components/kpi/ProgramsDashboard";

export const metadata: Metadata = {
  title: "Programs dashboard",
  description:
    "Funding, progress, coverage and KPI status across IITA's programs.",
};

export default function ProgramsDashboardPage() {
  return <ProgramsDashboard />;
}
