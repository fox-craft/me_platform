import { notFound } from "next/navigation";
import { PROJECTS } from "@/lib/mocks/fixtures";
import ProjectDetail from "@/components/project/ProjectDetail";

export default async function ProjectDetailPage(
  { params }: { params: Promise<{ projectId: string }>; }
) {
  const { projectId } = await params;
  const project = PROJECTS.find((p) => p.id === projectId);
  if (!project) notFound();

  return (
    <ProjectDetail project={project}/>
  );
}
