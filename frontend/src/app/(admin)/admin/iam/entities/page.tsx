import type { Metadata } from "next";
import { EntitiesView } from "@/components/iam/EntitiesView";

export const metadata: Metadata = {
  title: "Entities",
  description:
    "Manage the organisational hierarchy of institutions and partners.",
};

export default function AdminEntitiesPage() {
  return <EntitiesView />;
}
