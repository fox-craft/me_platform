import type { Permission, Role, SessionUser } from "@/types/index";

/**
 * Permission checks shared by server and client code (lib/permissions.tsx re-exports them
 * for components).
 * - "*" in the user's permission list grants everything.
 * - A namespace wildcard like "admin:*" grants every permission that starts with "admin:".
 * - `required` may be a single permission or a list; a list is satisfied if the user has
 *   ANY one of them.
 */
export function hasPermission(
  user: Pick<SessionUser, "permissions"> | undefined | null,
  required?: Permission | Permission[]
): boolean {
  if (!required) return true;
  if (!user?.permissions?.length) return false;
  if (user.permissions.includes("*")) return true;

  const requiredList = Array.isArray(required) ? required : [required];
  return requiredList.some((perm) =>
    user.permissions.some((granted) => {
      if (granted === perm) return true;
      if (granted.endsWith(":*")) {
        const namespace = granted.slice(0, -1);
        return perm.startsWith(namespace);
      }
      return false;
    })
  );
}

export function hasRole(user: Pick<SessionUser, "roles"> | undefined | null, roles: Role | Role[]): boolean {
  if (!user?.roles?.length) return false;
  const roleList = Array.isArray(roles) ? roles : [roles];
  return roleList.some((role) => user.roles.includes(role));
}
