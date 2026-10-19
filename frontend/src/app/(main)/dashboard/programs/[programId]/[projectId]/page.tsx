import type { Metadata } from "next";
import { ProjectKpiView } from "@/components/kpi/ProjectKpiView";

export const metadata: Metadata = {
  title: "Project KPIs",
  description: "KPI performance, trends and source data for a project.",
};

export default async function ProjectKpisPage({
  params,
}: {
  params: Promise<{ programId: string; projectId: string }>;
}) {
  const { programId, projectId } = await params;
  return <ProjectKpiView programId={programId} projectId={projectId} />;
}
