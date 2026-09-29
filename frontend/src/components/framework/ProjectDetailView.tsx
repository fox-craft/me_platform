"use client";

import * as React from "react";
import Link from "next/link";
import { Alert, Box, Button, Chip, Skeleton, Stack, Typography } from "@mui/material";
import ArrowBackRoundedIcon from "@mui/icons-material/ArrowBackRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import { ProjectFormDialog } from "./ProjectFormDialog";
import { ProjectProgressSummary } from "./ProjectProgressSummary";
import { ProjectIndicatorsSection } from "./ProjectIndicatorsSection";
import { ProjectActivitiesSection } from "./ProjectActivitiesSection";
import { useProject } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { usePermissions } from "@/lib/permissions";

/** One project: its progress, the indicators it reports and the activities it carries out. */
export function ProjectDetailView({ projectId }: { projectId: string }) {
  const { has } = usePermissions();
  const project = useProject(projectId);
  const owners = useEntityTree({ select: entityNames });
  const [editing, setEditing] = React.useState(false);
  const p = project.data;

  return (
    <Stack spacing={3}>
      <Box>
        <Button component={Link} href="/admin/framework/projects" startIcon={<ArrowBackRoundedIcon />} size="small">
          Projects
        </Button>
      </Box>
      {project.error ? (
        <Alert severity="error">{project.error.message}</Alert>
      ) : (
        <Stack direction={{ xs: "column", md: "row" }} spacing={2} sx={{ justifyContent: "space-between" }}>
          <Stack spacing={0.75} sx={{ minWidth: 0 }}>
            {p ? (
              <>
                <Stack direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap" }}>
                  <Chip size="small" label={p.code} />
                  {p.currency && <Chip size="small" variant="outlined" label={p.currency} />}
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
                <Typography variant="h5" sx={{ fontWeight: 700 }}>
                  {p.name}
                </Typography>
                {p.summary && (
                  <Typography variant="body2" color="text.secondary">
                    {p.summary}
                  </Typography>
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
      <ProjectActivitiesSection projectId={projectId} currency={p?.currency} />
      <ProjectIndicatorsSection projectId={projectId} />

      {editing && p && <ProjectFormDialog project={p} onClose={() => setEditing(false)} />}
    </Stack>
  );
}
