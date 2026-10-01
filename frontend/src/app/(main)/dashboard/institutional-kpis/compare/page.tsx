import { KpiCompare } from "@/components/kpi/compare/KpiCompare";

/** /dashboard/institutional-kpis/compare?kpiId=… — without a kpiId the page asks for one. */
export default async function KpiComparePage({ searchParams }: { searchParams: Promise<{ kpiId?: string }> }) {
  const { kpiId } = await searchParams;
  return <KpiCompare kpiId={kpiId ?? null} />;
}
