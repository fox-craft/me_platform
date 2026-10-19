import type { Metadata } from "next";
import { RolesView } from "@/components/iam/RolesView";

export const metadata: Metadata = {
  title: "Roles & permissions",
  description:
    "Manage roles, their permissions, data scope and privacy rules.",
};

export default function AdminRolesPage() {
  return <RolesView />;
}
