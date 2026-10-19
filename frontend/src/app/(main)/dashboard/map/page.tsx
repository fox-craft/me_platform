import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { auth } from "@/auth";
import { GisView } from "@/components/gis/GisView";

export const metadata: Metadata = {
  title: "GIS Map",
  description:
    "Map of the survey data collected across projects and programs.",
};

/** The map shows individual submissions, so aggregates-only roles are sent away (the API refuses them too). */
export default async function GisPage() {
  const session = await auth();
  if (session?.user?.policy?.aggregatesOnly) redirect("/");
  return <GisView />;
}
