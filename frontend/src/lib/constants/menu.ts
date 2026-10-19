import type { MenuItem } from "@/types/index";

/** "View" menus: everyday M&E navigation, shown at the top of the sidebar. */
export const VIEW_MENU: MenuItem[] = [
  {
    id: "dashboards",
    label: "Dashboards",
    icon: "Dashboard",
    permission: "dashboard:view",
    children: [
      {
        id: "dashboards-overview",
        label: "Institutional Overview",
        href: "/dashboard",
        permission: "dashboard:view"
      },
      {
        id: "dashboards-institutional",
        label: "KPIs Overview",
        href: "/dashboard/institutional-kpis",
        permission: "dashboard:institutional-kpis:view",
      },
      {
        id: "dashboards-program",
        label: "Programs Overview",
        href: "/dashboard/programs",
        permission: "dashboard:programs:view",
      },
      {
        id: "dashboards-projects",
        label: "Projects Overview",
        href: "/dashboard/projects",
        permission: "dashboard:projects:view",
      },
    ],
  },
  {
    id: "gis",
    label: "GIS Map",
    icon: "Map",
    href: "/dashboard/map",
    permission: "dashboard:map:view",
    individualData: true,
  },
  {
    id: "compare",
    label: "Compare",
    icon: "Compare",
    href: "/dashboard/compare",
    permission: "dashboard:compare:view",
  },
  {
    id: "data",
    label: "Data",
    icon: "TableChart",
    href: "/dashboard/data",
    permission: "dashboard:data:view",
  },
];

/** Admin menus: sit in their own section near the bottom of the sidebar,
 *  above the user's avatar, and are only visible to admin-level roles. */
export const ADMIN_MENU: MenuItem[] = [
  {
    id: "admin-framework",
    label: "M&E Framework",
    icon: "Hub",
    // anyone who may open one of its pages; each child keeps its own permission, and the group
    // hides when none is left (so enumerators see only Forms)
    permission: ["admin:framework:view", "forms:view", "forms:collect"],
    children: [
      { id: "admin-framework-kpis", label: "KPIs", href: "/admin/framework/kpis", permission: "admin:framework:view" },
      { id: "admin-framework-programs", label: "Programs", href: "/admin/framework/programs", permission: "admin:framework:view" },
      { id: "admin-framework-projects", label: "Projects", href: "/admin/framework/projects", permission: "admin:framework:view" },
      { id: "admin-framework-forms", label: "Forms", href: "/admin/framework/forms", permission: ["forms:view", "forms:collect"] },
    ],
  },
  {
    id: "admin-data",
    label: "Data",
    icon: "Storage",
    permission: ["outcomes:view", "data:view"],
    children: [
      { id: "admin-data-outcomes", label: "Outcomes", href: "/admin/data/outcomes", permission: "outcomes:view" },
      { id: "admin-data-logs", label: "Data logs", href: "/admin/data/logs", permission: "data:view" },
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
