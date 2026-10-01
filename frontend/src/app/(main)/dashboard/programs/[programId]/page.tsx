import { ProgramKpiView } from "@/components/kpi/ProgramKpiView";

export default async function ProgramKpisPage({ params }: { params: Promise<{ programId: string }> }) {
  const { programId } = await params;
  return <ProgramKpiView programId={programId} />;
}
