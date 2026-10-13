"use client";

import NextLink from "next/link";
import { usePathname } from "next/navigation";
import { Breadcrumbs as MuiBreadcrumbs, Link, Typography } from "@mui/material";
import NavigateNextRoundedIcon from "@mui/icons-material/NavigateNextRounded";
import { useKpiOptions, useProgramOptions, useProjectOptions } from "@/lib/framework/queries";

const LABEL_OVERRIDES: Record<string, string> = {
  dashboard: "Dashboard",
  "institutional-kpis": "Institutional KPIs",
  programs: "Programs",
  projects: "Projects",
  data: "Data",
  outcomes: "Outcomes",
  logs: "Data logs",
  map: "GIS Map",
  forms: "Forms",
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

type RecordKind = "program" | "project" | "kpi";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
/** The path segment before an id says what the id is of. */
const KIND_AFTER: Record<string, RecordKind> = { programs: "program", projects: "project", kpis: "kpi" };
/** What an id reads as until (or unless) its code can be looked up. */
const FALLBACK: Record<RecordKind, string> = { program: "Program", project: "Project", kpi: "KPI" };

const codesById = (list: { id: string; code: string }[]) =>
  Object.fromEntries(list.map((item) => [item.id, item.code])) as Record<string, string>;

/**
 * A label per path segment. An id segment shows the code of the program, project or KPI it
 * refers to, never the database id: `/programs/{id}` is a program, `/kpis/{id}` a KPI, and the
 * id after a program's (`/dashboard/programs/{programId}/{projectId}`) a project. The codes come
 * from the cached option lists, fetched only on pages that have such an id.
 */
function useSegmentLabels(segments: string[]): string[] {
  const kinds: (RecordKind | null)[] = [];
  segments.forEach((segment, i) => {
    if (!UUID.test(segment)) kinds.push(null);
    else kinds.push(KIND_AFTER[segments[i - 1]] ?? (kinds[i - 1] === "program" ? "project" : null));
  });
  const needs = (kind: RecordKind) => kinds.includes(kind);
  const programs = useProgramOptions({ select: codesById, enabled: needs("program") });
  const projects = useProjectOptions({ select: codesById, enabled: needs("project") });
  const kpis = useKpiOptions({ select: codesById, enabled: needs("kpi") });
  const codes = { program: programs.data, project: projects.data, kpi: kpis.data };

  return segments.map((segment, i) => {
    const kind = kinds[i];
    if (kind) return codes[kind]?.[segment] ?? FALLBACK[kind];
    if (UUID.test(segment) && segments[i - 1] === "forms") return "Fill in";
    return UUID.test(segment) ? "Details" : humanize(segment);
  });
}

export function usePageTitle(): string {
  const pathname = usePathname();
  const labels = useSegmentLabels(pathname.split("/").filter(Boolean));
  return labels.length === 0 ? "Dashboard" : labels[labels.length - 1];
}

export function PageBreadcrumbs() {
  const pathname = usePathname();
  const segments = pathname.split("/").filter(Boolean);
  const labels = useSegmentLabels(segments);

  if (segments.length === 0) return null;

  const crumbs = segments.map((segment, index) => ({
    label: labels[index],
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
