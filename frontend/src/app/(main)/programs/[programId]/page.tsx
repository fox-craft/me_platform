import { ProgramOverview } from "@/components/programs/ProgramOverview";

export default async function ProgramDetailPage({ params }: { params: Promise<{ programId: string }> }) {
  const { programId } = await params;
  return <ProgramOverview programId={programId} />;
}
