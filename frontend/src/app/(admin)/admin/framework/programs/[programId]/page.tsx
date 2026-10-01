import { ProgramDetailView } from "@/components/framework/ProgramDetailView";

export default async function AdminProgramPage({ params }: { params: Promise<{ programId: string }> }) {
  const { programId } = await params;
  return <ProgramDetailView programId={programId} />;
}
