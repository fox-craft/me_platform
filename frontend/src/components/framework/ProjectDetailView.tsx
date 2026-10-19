"use client";

import * as React from "react";
import Link from "next/link";
import { Alert, Box, Button, Chip, Skeleton, Stack, Typography } from "@mui/material";
import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { AdminAreasText } from "@/components/geo/AdminAreasField";
import { ProjectFormDialog } from "./ProjectFormDialog";
import { money } from "./shared";
import { ProjectProgressSummary } from "./ProjectProgressSummary";
import { ProjectIndicatorsSection } from "./ProjectIndicatorsSection";
import { ProjectActivitiesSection } from "./ProjectActivitiesSection";
import { ProjectKpiStatusSection } from "./ProjectKpiStatusSection";
import { ProjectFormsSection } from "@/components/forms/ProjectFormsSection";
import { useProjectSummaries } from "@/lib/dashboard/queries";
import { useProgramOptions, useProject } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS } from "@/types/dashboard";
import { PROJECT_STATUS_LABELS } from "@/types/framework";

/**
 * One project: its programs, progress, where its KPIs stand, the activities it carries out and
 * the indicators it reports.
 */
export function ProjectDetailView({ projectId }: { projectId: string }) {
  const { has } = usePermissions();
  const project = useProject(projectId);
  const owners = useEntityTree({ select: entityNames });
  // shares the cache entry of ProjectKpiStatusSection
  const summary = useProjectSummaries({ projectId }, { select: (list) => list[0] ?? null });
  const programs = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((p) => [p.id, p])) as Record<string, { code: string; name: string }>,
  });
  const [editing, setEditing] = React.useState(false);
  const p = project.data;
  const s = summary.data;

  return (
    <Stack spacing={3}>
      {project.error ? (
        <Alert severity="error">{project.error.message}</Alert>
      ) : (
        <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ justifyContent: "space-between" }}>
          <Stack spacing={0.75} sx={{ minWidth: 0 }}>
            {p ? (
              <>

                <Typography variant="h5" sx={{ fontWeight: 700 }}>
                  {p.name}
                </Typography>
                {(p.summary) && (
                  <Typography variant="body2" color="text.secondary">
                    {p.summary}
                  </Typography>
                )}
                <Stack direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap" }}>
                  <Chip size="small" label={p.code} />
                  {p.status && <Chip size="small" color="primary" variant="outlined" label={PROJECT_STATUS_LABELS[p.status]} />}
                  {s && <StatusChip status={KPI_STATUS_LABELS[s.status]} />}
                  {p.ownerEntityId && owners.data?.[p.ownerEntityId] && (
                    <Typography variant="caption" color="text.secondary">
                      {owners.data[p.ownerEntityId]}
                    </Typography>
                  )}
                  {p.linkedEntityIds.length > 0 && (
                    <Typography variant="caption" color="text.secondary">
                      · with {p.linkedEntityIds.map((id) => owners.data?.[id] ?? "partner").join(", ")}
                    </Typography>
                  )}
                </Stack>
                <Stack direction="row" sx={{ flexWrap: "wrap", columnGap: 3, rowGap: 0.5 }}>
                  {(
                    [
                      ["Duration", yearsLabel(p.startYear ?? p.endYear, p.endYear)],
                      ["Project manager", p.manager?.name],
                      ["Total budget", p.budget != null ? money(p.budget, p.currency) : null],
                    ] as const
                  )
                    .filter(([, value]) => value)
                    .map(([label, value]) => (
                      <Typography key={label} variant="body2">
                        <Typography component="span" variant="body2" color="text.secondary">
                          {label}:
                        </Typography>{" "}
                        {value}
                      </Typography>
                    ))}
                </Stack>
                <AdminAreasText areas={p.areas} max={8} />
                {s && s.programIds.length > 0 && (
                  <Stack direction="row" sx={{ alignItems: "center", flexWrap: "wrap", gap: 1 }}>
                    <Typography variant="body2" color="text.secondary">
                      Reports under
                    </Typography>
                    {s.programIds.map((id) => (
                      <Chip
                        key={id}
                        size="small"
                        variant="outlined"
                        label={programs.data?.[id] ? `${programs.data[id].code} · ${programs.data[id].name}` : "…"}
                        component={Link}
                        href={`/admin/framework/programs/${id}`}
                        clickable
                      />
                    ))}
                  </Stack>
                )}
              </>
            ) : (
              <>
                <Skeleton width={120} />
                <Skeleton width={360} height={36} />
              </>
            )}
          </Stack>
          {p && has(["projects:edit", "projects:edit:own"]) && (
            <Box>
              <Button variant="outlined" startIcon={<EditRoundedIcon />} onClick={() => setEditing(true)}>
                Edit project
              </Button>
            </Box>
          )}
        </Stack>
      )}

      <ProjectProgressSummary projectId={projectId} currency={p?.currency} />
      <ProjectKpiStatusSection projectId={projectId} />
      <ProjectActivitiesSection projectId={projectId} currency={p?.currency} />
      <ProjectFormsSection projectId={projectId} />
      <ProjectIndicatorsSection projectId={projectId} />

      {editing && p && <ProjectFormDialog project={p} onClose={() => setEditing(false)} />}
    </Stack>
  );
}
