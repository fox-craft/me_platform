import type { Permission, Role } from "@/types/index";

/**
 * The platform's apps, as the app launcher (waffle menu) and the post-sign-in redirect see
 * them. Internal apps are routes of this Next.js app; external ones live on their own
 * subdomain and share the Keycloak sign-in, so opening them needs no second login.
 */
export interface LauncherApp {
  id: string;
  label: string;
  description: string;
  href: string;
  /** Opens another subdomain (full page load) instead of a client-side route. */
  external?: boolean;
  /** Key in components/layout/icon-registry. */
  icon: string;
  /** Tile colour (white icon on it), readable on light and dark surfaces, so apps are told apart at a glance. */
  color: string;
  /** Needed to see the app; any one of a list. Omit for apps everyone gets. */
  permission?: Permission | Permission[];
  /** Also needed: one of these roles (apps that are not about a permission but about who the user is). */
  roles?: Role[];
}

/** Runtime URLs of the apps on other subdomains (server env, read in the root layout). */
export interface LauncherEnv {
  /** Keycloak account console (profile, password, two-factor, sessions). */
  accountUrl?: string | null;
  /** KoboToolbox's FormBuilder (KPI), once it is connected. */
  koboUrl?: string | null;
  /** The documentation site, at app.<domain>/guides/ (user guides, administration, IT, SSV documents). */
  docsUrl?: string | null;
}

export function launcherApps(env: LauncherEnv): LauncherApp[] {
  const apps: LauncherApp[] = [
    {
      id: "dashboards",
      label: "Dashboards",
      description: "Institutional, program and project KPIs",
      href: "/dashboard",
      icon: "Dashboard",
      color: "#f26522",
      permission: "dashboard:view",
    },
    {
      id: "gis",
      label: "GIS Map",
      description: "Where the data was collected",
      href: "/dashboard/map",
      icon: "Map",
      color: "#1f8a4c",
      permission: "dashboard:map:view",
    },
    {
      id: "forms",
      label: "Forms",
      description: "Your projects' data collection forms",
      href: "/admin/framework/forms",
      icon: "Assignment",
      color: "#c94f14",
      permission: ["forms:view", "forms:collect"],
    },
    {
      id: "framework",
      label: "M&E Framework",
      description: "KPIs, programs, projects and targets",
      href: "/admin/framework/kpis",
      icon: "Hub",
      color: "#2c5d8f",
      permission: "admin:framework:view",
    },
    {
      id: "data",
      label: "Data",
      description: "Raw outcome data behind the KPIs",
      href: "/dashboard/data",
      icon: "TableChart",
      color: "#c77700",
      permission: "dashboard:data:view",
    },
    {
      id: "iam",
      label: "Identity & Access",
      description: "Users, roles and organisations",
      href: "/admin/iam/users",
      icon: "AdminPanelSettings",
      color: "#4b5d78",
      permission: "admin:iam:view",
    },
  ];
  if (env.koboUrl) {
    apps.push({
      id: "formbuilder",
      label: "FormBuilder",
      description: "Build and deploy data collection forms (KoboToolbox)",
      href: env.koboUrl,
      external: true,
      icon: "DesignServices",
      color: "#7a4fa0",
      // granted to SUPER_ADMIN, ADMIN, DATA_MANAGER and MEL_STAFF by default, and per user
      permission: "formbuilder:access",
    });
  }
  if (env.docsUrl) {
    apps.push({
      id: "docs",
      label: "Documentation",
      description: "User guides, administration and IT guides",
      href: env.docsUrl,
      external: true,
      icon: "MenuBook",
      color: "#2f7d7a",
      // for everyone: the guides are organised by role. A separate static site, so a full page load: opens in a new tab
    });
  }
  if (env.accountUrl) {
    apps.push({
      id: "account",
      label: "My Account",
      description: "Password, two-factor and sessions",
      href: env.accountUrl,
      external: true,
      icon: "ManageAccounts",
      color: "#5a5f6a",
    });
  }
  return apps;
}
