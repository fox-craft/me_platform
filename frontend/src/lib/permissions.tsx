"use client";

import * as React from "react";
import { useSession } from "next-auth/react";
import type { MenuItem, Permission, Role, SessionUser } from "@/types/index";
import { hasPermission, hasRole, rawDataRestriction } from "@/lib/access";

export { hasPermission, hasRole, rawDataRestriction };

/** Recursively filters menu items the current user cannot access. */
export function filterMenuByPermission(
  items: MenuItem[],
  user: Pick<SessionUser, "permissions" | "policy"> | undefined | null
): MenuItem[] {
  return items.reduce<MenuItem[]>((visibleItems, item) => {
    const children = item.children ? filterMenuByPermission(item.children, user) : undefined;

    if (!hasPermission(user, item.permission)) return visibleItems;
    if (item.individualData && user?.policy?.aggregatesOnly) return visibleItems;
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
    /** Why individual submissions may not be shown to this user, or null when they may. */
    rawDataRestriction: rawDataRestriction(user),
  };
}
