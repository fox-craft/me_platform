"use client";

import * as React from "react";
import { useSession } from "next-auth/react";
import type { MenuItem, Permission, Role, SessionUser } from "@/types/index";

/**
 * Checks whether `user` satisfies `required`.
 * - "*" in the user's permission list grants everything.
 * - A namespace wildcard like "admin:*" grants every permission that
 *   starts with "admin:".
 * - `required` may be a single permission or a list; a list is satisfied if
 *   the user has ANY one of them.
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

/** Recursively filters menu items the current user cannot access. */
export function filterMenuByPermission(
  items: MenuItem[],
  user: Pick<SessionUser, "permissions"> | undefined | null
): MenuItem[] {
  return items.reduce<MenuItem[]>((visibleItems, item) => {
    const children = item.children ? filterMenuByPermission(item.children, user) : undefined;

    if (!hasPermission(user, item.permission)) return visibleItems;
    if (item.children && children?.length === 0) return visibleItems;

    visibleItems.push(children ? { ...item, children } : item);
    return visibleItems;
  }, []);
}

/** Declarative permission gate: hides children (or renders `fallback`) when
 *  the current user lacks `permission`. */
export function Can({
  permission,
  children,
  fallback = null,
}: {
  permission?: Permission | Permission[];
  children: React.ReactNode;
  fallback?: React.ReactNode;
}) {
  const { has } = usePermissions();
  return has(permission) ? <>{children}</> : <>{fallback}</>;
}

/** Client-side hook for permission-aware rendering. */
export function usePermissions() {
  const { data: session } = useSession();
  const user = session?.user as SessionUser | undefined;

  return {
    user,
    has: (required?: Permission | Permission[]) => hasPermission(user, required),
    hasRole: (roles: Role | Role[]) => hasRole(user, roles),
  };
}
