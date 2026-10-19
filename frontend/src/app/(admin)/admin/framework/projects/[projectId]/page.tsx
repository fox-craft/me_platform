import type { Metadata } from "next";
import { ProjectDetailView } from "@/components/framework/ProjectDetailView";

export const metadata: Metadata = {
  title: "Project details",
  description:
    "A project's progress, KPI status, activities and indicators.",
};

export default async function AdminProjectPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await params;
  return <ProjectDetailView projectId={projectId} />;
}
