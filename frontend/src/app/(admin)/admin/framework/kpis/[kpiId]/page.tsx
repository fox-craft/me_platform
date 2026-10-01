import { KpiDetailView } from "@/components/framework/KpiDetailView";

export default async function AdminKpiPage({ params }: { params: Promise<{ kpiId: string }> }) {
  const { kpiId } = await params;
  return <KpiDetailView kpiId={kpiId} />;
}
