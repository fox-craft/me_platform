"use client";

import * as React from "react";
import { Alert, Box, Button, Skeleton, Stack } from "@mui/material";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ProjectFormDialog } from "./ProjectFormDialog";
import { ProjectDetails } from "./ProjectDetails";
import { ProjectProgressSummary } from "./ProjectProgressSummary";
import { ProjectIndicatorsSection } from "./ProjectIndicatorsSection";
import { ProjectActivitiesSection } from "./ProjectActivitiesSection";
import { ProjectKpiStatusSection } from "./ProjectKpiStatusSection";
import { ProjectFormsSection } from "@/components/forms/ProjectFormsSection";
import { useProject } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";

/**
 * One project: header, details, progress cards, then where its KPIs stand, the activities it
 * carries out, its data collection forms and the indicators it reports.
 */
export function ProjectDetailView({ projectId }: { projectId: string }) {
  const { has } = usePermissions();
  const project = useProject(projectId);
  const [editing, setEditing] = React.useState(false);
  const p = project.data;

  return (
    <Stack spacing={3}>
      {project.error ? (
        <Alert severity="error">{project.error.message}</Alert>
      ) : p ? (
        <Box>
          <PageHeader
            title={p.name}
            description={p.summary}
            action={
              has(["projects:edit", "projects:edit:own"]) && (
                <Button variant="outlined" startIcon={<EditRoundedIcon />} onClick={() => setEditing(true)}>
                  Edit project
                </Button>
              )
            }
          />
          <ProjectDetails project={p} />
        </Box>
      ) : (
        <>
          <Skeleton width={120} />
          <Skeleton width={360} height={36} />
        </>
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
