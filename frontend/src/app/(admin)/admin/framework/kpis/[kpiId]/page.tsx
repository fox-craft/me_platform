import type { Metadata } from "next";
import { KpiDetailView } from "@/components/framework/KpiDetailView";

export const metadata: Metadata = {
  title: "KPI details",
  description:
    "A KPI's performance and the programs and projects reporting it.",
};

export default async function AdminKpiPage({ params }: { params: Promise<{ kpiId: string }> }) {
  const { kpiId } = await params;
  return <KpiDetailView kpiId={kpiId} />;
}
