import { ProgramKpiView } from "@/components/kpi/ProgramKpiView";
import { getProgram } from "@/lib/mocks/kpi-fixtures";
import { notFound } from "next/navigation";

export default async function ProgramKpisPage({
    params,
}: {
    params: Promise<{ programId: string }>;
}) {
    const { programId } = await params;
    const program = getProgram(programId);

    if (!program) notFound();

    return <ProgramKpiView program={program} />;
}