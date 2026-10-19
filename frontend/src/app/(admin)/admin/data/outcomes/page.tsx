import type { Metadata } from "next";
import { OutcomesManager } from "@/components/data/OutcomesManager";

export const metadata: Metadata = {
  title: "Outcomes",
  description: "Review the outcomes extracted from the data sources: approve them for the dashboards, flag or reject them.",
};

export default function AdminOutcomesPage() {
  return <OutcomesManager />;
}
