import type { Metadata } from "next";
import { ProjectsView } from "@/components/framework/ProjectsView";

export const metadata: Metadata = {
  title: "Projects",
  description:
    "Manage the organisation's projects, their indicators, activities, partners and donors.",
};

export default function AdminProjectsPage() {
  return <ProjectsView />;
}
