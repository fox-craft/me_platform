import type { Metadata } from "next";
import { ProjectsView } from "@/components/framework/ProjectsView";

export const metadata: Metadata = {
  title: "Projects",
  description:
    "Manage IITA's projects, their indicators, activities, partners and donors.",
};

export default function AdminProjectsPage() {
  return <ProjectsView />;
}
