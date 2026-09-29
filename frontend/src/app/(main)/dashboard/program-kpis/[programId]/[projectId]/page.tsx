import { ProjectKpiView } from "@/components/kpi/ProjectKpiView";
import { getProject } from "@/lib/mocks/kpi-fixtures";
import { notFound } from "next/navigation";

export default async function ProjectKpisPage({
    params,
}: {
    params: Promise<{ programId: string; projectId: string }>;
}) {
    const { programId, projectId } = await params;
    const project = getProject(programId, projectId);

    if (!project) notFound();

    return <ProjectKpiView project={project} />;
}