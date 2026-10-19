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

/**
 * Why the user may not see individual submissions, or null when they may. Submissions are raw
 * survey records that can hold names and identification numbers, so they need the sensitive data
 * permission and are never shown to aggregates-only roles (the API enforces the same).
 */
export function rawDataRestriction(
  user: Pick<SessionUser, "permissions" | "policy"> | undefined | null,
): string | null {
  if (user?.policy?.aggregatesOnly) {
    return "Your role is limited to aggregated figures, so individual submissions are not shown: they are survey records that can contain personal information such as names and identification numbers.";
  }
  if (!hasPermission(user, "data:sensitive:view")) {
    return "Individual submissions are not shown because your role does not have the sensitive data permission: they are survey records that can contain personal information such as names and identification numbers.";
  }
  return null;
}
