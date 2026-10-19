import type { Metadata } from "next";
import { ProgramKpiView } from "@/components/kpi/ProgramKpiView";

export const metadata: Metadata = {
  title: "Program KPIs",
  description: "KPI performance, trends and projects of a program.",
};

export default async function ProgramKpisPage({ params }: { params: Promise<{ programId: string }> }) {
  const { programId } = await params;
  return <ProgramKpiView programId={programId} />;
}
