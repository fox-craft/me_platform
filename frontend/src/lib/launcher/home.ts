import { hasPermission, hasRole } from "@/lib/access";
import type { SessionUser } from "@/types/index";
import type { LauncherApp } from "./apps";

type HomeUser = Pick<SessionUser, "roles" | "permissions" | "entity">;

/** Whether the user may open the app: its permission, and one of its roles when it names some. */
export function canOpen(user: Pick<SessionUser, "roles" | "permissions"> | null | undefined, app: LauncherApp): boolean {
  return hasPermission(user, app.permission) && (!app.roles?.length || hasRole(user, app.roles));
}

/**
 * Where a user lands after signing in (the app launcher's "home"), from their roles and tenant
 * (entityId). Rules are tried in order; the first whose role/tenant condition holds and whose
 * page the user may open wins. Users outside the root tenant (partners, donors) start from the
 * projects they are linked to; leaders start from their own programs or projects.
 */
const HOME_RULES: { when: (user: HomeUser) => boolean; path: string; permission: string }[] = [
  {
    when: (user) => !!user.entity && user.entity.type !== undefined && user.entity.type !== "PARENT",
    path: "/dashboard/projects",
    permission: "dashboard:projects:view",
  },
  { when: (user) => hasRole(user, "PROGRAM_LEADER"), path: "/dashboard/programs", permission: "dashboard:programs:view" },
  {
    when: (user) => hasRole(user, ["PROJECT_LEADER", "PROJECT_DATA_OFFICER"]),
    path: "/dashboard/projects",
    permission: "dashboard:projects:view",
  },
  { when: () => true, path: "/dashboard", permission: "dashboard:view" },
  // enumerators: straight to the forms they fill in
  { when: () => true, path: "/admin/framework/forms", permission: "forms:collect" },
  { when: () => true, path: "/admin/iam/users", permission: "admin:iam:view" },
  { when: () => true, path: "/admin/framework/kpis", permission: "admin:framework:view" },
];

/** The user's home: a path in this app, an external app's URL (e.g. data collection only), or null. */
export function homeFor(user: HomeUser, apps: LauncherApp[]): string | null {
  const rule = HOME_RULES.find((r) => r.when(user) && hasPermission(user, r.permission));
  if (rule) return rule.path;
  const external = apps.filter((app) => app.external && app.id !== "account" && canOpen(user, app));
  // e.g. someone who only builds forms
  return external.length === 1 ? external[0].href : null;
}
