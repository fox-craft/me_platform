import type { Metadata } from "next";
import { KpiCompare } from "@/components/kpi/compare/KpiCompare";

export const metadata: Metadata = {
  title: "Compare KPIs",
  description: "Compare one KPI across programs or projects side by side.",
};

/** /dashboard/compare?kpiId=… — without a kpiId the page asks for one. */
export default async function KpiComparePage({ searchParams }: { searchParams: Promise<{ kpiId?: string }> }) {
  const { kpiId } = await searchParams;
  return <KpiCompare kpiId={kpiId ?? null} />;
}
