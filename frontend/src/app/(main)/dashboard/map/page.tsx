import type { Metadata } from "next";
import { GisView } from "@/components/gis/GisView";

export const metadata: Metadata = {
  title: "GIS Map",
  description:
    "Map of the survey data collected across projects and programs.",
};

export default function GisPage() {
  return <GisView />;
}
