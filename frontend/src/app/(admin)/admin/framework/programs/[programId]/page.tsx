import type { Metadata } from "next";
import { ProgramDetailView } from "@/components/framework/ProgramDetailView";

export const metadata: Metadata = {
  title: "Program details",
  description: "A program's KPI status, activity progress and projects.",
};

export default async function AdminProgramPage({ params }: { params: Promise<{ programId: string }> }) {
  const { programId } = await params;
  return <ProgramDetailView programId={programId} />;
}
