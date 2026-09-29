import { UsersView } from "@/components/iam/UsersView";

export default async function AdminUsersPage({
  searchParams,
}: {
  searchParams: Promise<{ entityId?: string; status?: string }>;
}) {
  const { entityId, status } = await searchParams;
  return <UsersView initialEntityId={entityId} initialStatus={status} />;
}
