import type { MenuItem } from "@/types/index";

/** "View" menus: everyday M&E navigation, shown at the top of the sidebar. */
export const VIEW_MENU: MenuItem[] = [
  {
    id: "dashboards",
    label: "Dashboards",
    icon: "Dashboard",
    permission: "dashboard:view",
    children: [
      { id: "dashboards-overview", label: "Overview", href: "/dashboard", permission: "dashboard:view" },
      {
        id: "dashboards-institutional",
        label: "Institutional KPIs",
        href: "/dashboard/institutional-kpis",
        permission: "dashboard:institutional-kpis:view",
      },
      {
        id: "dashboards-program",
        label: "Program KPIs",
        href: "/dashboard/program-kpis",
        permission: "dashboard:program-kpis:view",
      },
    ],
  },
  {
    id: "programs",
    label: "Programs",
    icon: "AccountTree",
    href: "/programs",
    permission: "programs:view",
  },
  {
    id: "projects",
    label: "Projects",
    icon: "Assignment",
    href: "/projects",
    permission: "projects:view",
  },
  {
    id: "gis",
    label: "GIS Map",
    icon: "Map",
    href: "/gis",
    permission: "dashboard:view",
  },
  {
    id: "reports",
    label: "Reports",
    icon: "Summarize",
    href: "/reports",
    permission: "reports:view",
  },
];

/** Admin menus: sit in their own section near the bottom of the sidebar,
 *  above the user's avatar, and are only visible to admin-level roles. */
export const ADMIN_MENU: MenuItem[] = [
  {
    id: "admin-framework",
    label: "M&E Framework",
    icon: "Hub",
    permission: "admin:framework:view",
    children: [
      { id: "admin-framework-kpis", label: "KPIs", href: "/admin/framework/kpis", permission: "admin:framework:view" },
      { id: "admin-framework-programs", label: "Programs", href: "/admin/framework/programs", permission: "admin:framework:view" },
      { id: "admin-framework-projects", label: "Projects", href: "/admin/framework/projects", permission: "admin:framework:view" },
    ],
  },
  {
    id: "admin-iam",
    label: "Identity & Access",
    icon: "AdminPanelSettings",
    permission: "admin:iam:view",
    children: [
      { id: "admin-iam-users", label: "Users", href: "/admin/iam/users", permission: ["users:view", "users:manage"] },
      { id: "admin-iam-roles", label: "Roles & permissions", href: "/admin/iam/roles", permission: ["roles:view", "roles:manage"] },
      { id: "admin-iam-entities", label: "Entities", href: "/admin/iam/entities", permission: ["tenants:view", "tenants:manage"] },
    ],
  },
];
