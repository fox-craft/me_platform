import type { Metadata } from "next";
import { DashboardOverview } from "@/components/dashboard/DashboardOverview";

export const metadata: Metadata = {
  title: "Dashboard",
  description:
    "Overview of the organisation's headline outputs, programs and KPI status.",
};

export default function DashboardOverviewPage() {
  return <DashboardOverview />;
}
