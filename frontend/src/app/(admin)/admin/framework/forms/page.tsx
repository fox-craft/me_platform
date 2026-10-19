import type { Metadata } from "next";
import { FormsView } from "@/components/forms/FormsView";

export const metadata: Metadata = {
  title: "Forms",
  description:
    "Data collection forms linked to your projects and your personal data-collector links.",
};

export default function FormsPage() {
  return <FormsView />;
}
