"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  Alert,
  Button,
  Card,
  IconButton,
  InputAdornment,
  LinearProgress,
  Link as MuiLink,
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
import OpenInNewRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { ProjectFormDialog } from "./ProjectFormDialog";
import { ProgressBar, money } from "./shared";
import { useActivitySummaries, useDeleteProject, useProjects } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { useDebounced } from "@/lib/use-debounced";
import { usePermissions } from "@/lib/permissions";
import type { Project } from "@/types/framework";

/** Projects with their activity-based progress; open one to manage its indicators and activities. */
export function ProjectsView() {
  const router = useRouter();
  const { has } = usePermissions();
  const [search, setSearch] = React.useState("");
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(25);
  const projects = useProjects({ search: useDebounced(search), page, size });
  const ids = (projects.data?.content ?? []).map((p) => p.id);
  const summaries = useActivitySummaries(ids);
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
        {projects.isFetching && <LinearProgress />}
        {projects.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {projects.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Code</TableCell>
                <TableCell>Project</TableCell>
                <TableCell>Owner</TableCell>
                <TableCell>Progress</TableCell>
                <TableCell align="right">Budget</TableCell>
                <TableCell align="right">Spent</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {(projects.data?.content ?? []).map((project) => {
                const s = summaries.data?.[project.id];
                const href = `/admin/framework/projects/${project.id}`;
                return (
                  <TableRow key={project.id} hover>
                    <TableCell sx={{ fontWeight: 600, whiteSpace: "nowrap" }}>{project.code}</TableCell>
                    <TableCell sx={{ maxWidth: 360 }}>
                      <MuiLink component={Link} href={href} underline="hover" color="inherit">
                        <Typography variant="body2">{project.name}</Typography>
                      </MuiLink>
                      {s && (
                        <Typography variant="caption" color="text.secondary">
                          {s.activities ? `${s.completed}/${s.activities} activities completed` : "No activities yet"}
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>{(project.ownerEntityId && owners.data?.[project.ownerEntityId]) || "—"}</TableCell>
                    <TableCell>{s ? <ProgressBar value={s.progress} /> : "—"}</TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {s?.budget ? money(s.budget, project.currency) : "—"}
                    </TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {s?.budget ? money(s.spent, project.currency) : "—"}
                    </TableCell>
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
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
                        <IconButton size="small" component={Link} href={href}>
                          <OpenInNewRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                    </TableCell>
                  </TableRow>
                );
              })}
              {projects.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>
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
