import type { Metadata } from "next";
import { ProgramsView } from "@/components/framework/ProgramsView";

export const metadata: Metadata = {
  title: "Programs",
  description: "Manage the organisation's programs and their linked KPIs.",
};

export default function AdminProgramsPage() {
  return <ProgramsView />;
}
