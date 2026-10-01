import { ProjectKpiView } from "@/components/kpi/ProjectKpiView";

export default async function ProjectKpisPage({
  params,
}: {
  params: Promise<{ programId: string; projectId: string }>;
}) {
  const { programId, projectId } = await params;
  return <ProjectKpiView programId={programId} projectId={projectId} />;
}
