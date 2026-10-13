import type { Metadata } from "next";
import { CollectView } from "@/components/forms/CollectView";

export const metadata: Metadata = {
  title: "Fill in",
  description: "Fill in a data collection form.",
};

export default async function CollectPage({ params }: { params: Promise<{ formId: string }> }) {
  const { formId } = await params;
  return <CollectView formId={formId} />;
}
