"use client";

import * as React from "react";
import NextLink from "next/link";
import { useRouter } from "next/navigation";
import {
  Alert,
  Button,
  Card,
  Chip,
  IconButton,
  InputAdornment,
  LinearProgress,
  Link,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import OpenInNewRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { StatusChip } from "@/components/common/StatusChip";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { AdminAreasText } from "@/components/geo/AdminAreasField";
import { ProjectFormDialog } from "./ProjectFormDialog";
import { ProgressBar, money, pct } from "./shared";
import { useProjectSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries, useDeleteProject, useProgramOptions, useProjects } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { useDebounced } from "@/lib/use-debounced";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS, type ProjectSummary } from "@/types/dashboard";
import { PROJECT_STATUS_LABELS, type Project } from "@/types/framework";

/** select: summaries keyed by project id. */
const byProjectId = (list: ProjectSummary[]) => new Map(list.map((p) => [p.projectId, p]));

/** Projects of the framework, with their programs, activity progress, budget use and KPI status. */
export function ProjectsView() {
  const router = useRouter();
  const { has } = usePermissions();
  const [search, setSearch] = React.useState("");
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(25);
  const projects = useProjects({ search: useDebounced(search), page, size });
  const ids = (projects.data?.content ?? []).map((p) => p.id);
  // one request each for the page's KPI summaries and activity summaries
  const summaries = useProjectSummaries({ projectIds: ids }, { select: byProjectId, enabled: ids.length > 0 });
  const activities = useActivitySummaries(ids);
  const programCodes = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((p) => [p.id, p.code])) as Record<string, string>,
  });
  const owners = useEntityTree({ select: entityNames });
  const deleteProject = useDeleteProject();
  const [form, setForm] = React.useState<{ project: Project | null } | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  return (
    <>
      <PageHeader
        title="Projects"
        description="Projects, their indicators and their activities. Progress is the budget-weighted progress of each project's activities."
        action={
          has("projects:create") && (
            <Button variant="contained" startIcon={<AddRoundedIcon />} onClick={() => setForm({ project: null })}>
              New project
            </Button>
          )
        }
      />
      <Card>
        <Stack direction="row" sx={{ p: 2 }}>
          <TextField
            size="small"
            placeholder="Search code or name"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(0);
            }}
            slotProps={{
              input: {
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchRoundedIcon fontSize="small" />
                  </InputAdornment>
                ),
              },
            }}
            sx={{ width: 360, maxWidth: "100%" }}
          />
        </Stack>
        {(projects.isFetching || summaries.isFetching || activities.isFetching) && <LinearProgress />}
        {projects.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {projects.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Project</TableCell>
                <TableCell>Programs</TableCell>
                <TableCell>Owner</TableCell>
                <TableCell>Data</TableCell>
                <TableCell sx={{ width: 180 }}>Progress</TableCell>
                <TableCell align="right">Budget used</TableCell>
                <TableCell>KPI status</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {(projects.data?.content ?? []).map((project) => {
                const s = summaries.data?.get(project.id);
                const a = activities.data?.[project.id];
                const href = `/admin/framework/projects/${project.id}`;
                return (
                  <TableRow key={project.id} hover>
                    <TableCell sx={{ maxWidth: 380 }}>
                      <Link component={NextLink} href={href} underline="hover" sx={{ fontWeight: 600 }}>
                        {project.name}
                      </Link>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        {[
                          project.code,
                          project.status && PROJECT_STATUS_LABELS[project.status],
                          yearsLabel(project.startYear ?? project.endYear, project.endYear),
                          project.manager?.name,
                          a?.activities ? `${a.completed}/${a.activities} activities completed` : null,
                        ]
                          .filter(Boolean)
                          .join(" · ")}
                      </Typography>
                      <AdminAreasText areas={project.areas} max={3} />
                    </TableCell>
                    <TableCell>
                      <Stack direction="row" sx={{ gap: 0.5, flexWrap: "wrap" }}>
                        {(s?.programIds ?? []).map((id) => (
                          <Chip
                            key={id}
                            size="small"
                            variant="outlined"
                            label={programCodes.data?.[id] ?? "…"}
                            component={NextLink}
                            href={`/admin/framework/programs/${id}`}
                            clickable
                          />
                        ))}
                        {!s?.programIds.length && "—"}
                      </Stack>
                    </TableCell>
                    <TableCell>{(project.ownerEntityId && owners.data?.[project.ownerEntityId]) || "—"}</TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">
                        {yearsLabel(s?.firstYear, s?.lastYear) ?? "no data yet"}
                      </Typography>
                    </TableCell>
                    <TableCell>
                      {a?.activities ? (
                        <ProgressBar value={a.progress} />
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          no activities
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {a?.budget ? (
                        <>
                          <Typography variant="body2" component="span">
                            {pct(a.budgetUsed)}
                          </Typography>
                          <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                            {money(a.spent, project.currency)} of {money(a.budget, project.currency)}
                          </Typography>
                        </>
                      ) : (
                        "—"
                      )}
                    </TableCell>
                    <TableCell>{s ? <StatusChip status={KPI_STATUS_LABELS[s.status]} /> : "—"}</TableCell>
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      {/* the project dashboard lives under a program; a project in several opens its first */}
                      {has("dashboard:program-kpis:view") && s?.programIds[0] && (
                        <Tooltip title="View dashboard">
                          <IconButton
                            size="small"
                            component={NextLink}
                            href={`/dashboard/programs/${s.programIds[0]}/${project.id}`}
                          >
                            <InsightsRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      {has(["projects:edit", "projects:edit:own"]) && (
                        <Tooltip title="Edit">
                          <IconButton size="small" onClick={() => setForm({ project })}>
                            <EditRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      {has("projects:delete") && (
                        <Tooltip title="Delete">
                          <IconButton
                            size="small"
                            onClick={() =>
                              setConfirm({
                                title: `Delete ${project.code}?`,
                                message: "Its indicators and activities are removed; recorded outcomes are kept.",
                                confirmLabel: "Delete",
                                destructive: true,
                                onConfirm: () => deleteProject.mutateAsync(project).catch(() => {}),
                              })
                            }
                          >
                            <DeleteOutlineRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      <Tooltip title="Indicators & activities">
                        <IconButton size="small" component={NextLink} href={href}>
                          <OpenInNewRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                );
              })}
              {projects.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={8}>
                    <Typography variant="body2" color="text.secondary" sx={{ py: 3, textAlign: "center" }}>
                      No projects found.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={projects.data?.totalElements ?? 0}
          page={page}
          rowsPerPage={size}
          onPageChange={(_, p) => setPage(p)}
          onRowsPerPageChange={(e) => {
            setSize(parseInt(e.target.value, 10));
            setPage(0);
          }}
          rowsPerPageOptions={[10, 25, 50]}
        />
      </Card>
      {form && (
        <ProjectFormDialog
          key={form.project?.id ?? "new"}
          project={form.project}
          onClose={() => setForm(null)}
          onCreated={(created) => router.push(`/admin/framework/projects/${created.id}`)}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}
