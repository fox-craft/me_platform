import type { Metadata } from "next";
import { UsersView } from "@/components/iam/UsersView";

export const metadata: Metadata = {
  title: "Users",
  description:
    "Invite users, approve access requests and manage roles and access.",
};

export default async function AdminUsersPage({
  searchParams,
}: {
  searchParams: Promise<{ entityId?: string; status?: string }>;
}) {
  const { entityId, status } = await searchParams;
  return <UsersView initialEntityId={entityId} initialStatus={status} />;
}
