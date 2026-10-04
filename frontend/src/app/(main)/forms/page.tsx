import type { Metadata } from "next";
import { FormsView } from "@/components/forms/FormsView";

export const metadata: Metadata = { title: "Forms · IITA M&E Platform" };

export default function FormsPage() {
  return <FormsView />;
}
