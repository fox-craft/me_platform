import type { Metadata } from "next";
import { DataLogsView } from "@/components/data/DataLogsView";

export const metadata: Metadata = {
  title: "Data logs",
  description: "When each project form was last synced, and the submissions every data log holds.",
};

export default function AdminDataLogsPage() {
  return <DataLogsView />;
}
