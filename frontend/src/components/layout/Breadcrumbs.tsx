"use client";

import NextLink from "next/link";
import { usePathname } from "next/navigation";
import { Breadcrumbs as MuiBreadcrumbs, Link, Typography } from "@mui/material";
import NavigateNextRoundedIcon from "@mui/icons-material/NavigateNextRounded";

const LABEL_OVERRIDES: Record<string, string> = {
  dashboard: "Dashboard",
  "institutional-kpis": "Institutional KPIs",
  "program-kpis": "Program KPIs",
  programs: "Programs",
  projects: "Projects",
  reports: "Reports",
  gis: "GIS Map",
  admin: "Admin",
  framework: "M&E Framework",
  kpis: "KPIs",
  iam: "Identity & Access",
  users: "Users",
  entities: "Entities",
};

function humanize(segment: string): string {
  if (LABEL_OVERRIDES[segment]) return LABEL_OVERRIDES[segment];
  return segment
    .split("-")
    .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
    .join(" ");
}

export function usePageTitle(): string {
  const pathname = usePathname();
  const segments = pathname.split("/").filter(Boolean);
  if (segments.length === 0) return "Dashboard";
  return humanize(segments[segments.length - 1]);
}

export function PageBreadcrumbs() {
  const pathname = usePathname();
  const segments = pathname.split("/").filter(Boolean);

  if (segments.length === 0) return null;

  const crumbs = segments.map((segment, index) => ({
    label: humanize(segment),
    href: "/" + segments.slice(0, index + 1).join("/"),
    isLast: index === segments.length - 1,
  }));

  return (
    <MuiBreadcrumbs separator={<NavigateNextRoundedIcon fontSize="small" sx={{ color: "text.disabled" }} />}>
      {crumbs.map((crumb) =>
        crumb.isLast ? (
          <Typography key={crumb.href} variant="body2" sx={{ color: "text.primary", fontWeight: 600 }}>
            {crumb.label}
          </Typography>
        ) : (
          <Link
            key={crumb.href}
            component={NextLink}
            href={crumb.href}
            underline="hover"
            variant="body2"
            color="text.secondary"
          >
            {crumb.label}
          </Link>
        )
      )}
    </MuiBreadcrumbs>
  );
}
