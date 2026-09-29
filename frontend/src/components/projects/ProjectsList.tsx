"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Card,
  Chip,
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
  Typography,
} from "@mui/material";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { ProgressBar, money, pct } from "@/components/framework/shared";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { useProjectSummaries } from "@/lib/dashboard/queries";
import { useActivitySummaries, useProgramOptions, useProjects } from "@/lib/framework/queries";
import { useDebounced } from "@/lib/use-debounced";
import { KPI_STATUS_LABELS, type ProjectSummary } from "@/types/dashboard";

/** select: summaries keyed by project id. */
const byProjectId = (list: ProjectSummary[]) => new Map(list.map((p) => [p.projectId, p]));

/** Every project the user can see, with its programs, activity progress, budget use and KPI status. */
export function ProjectsList() {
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

  return (
    <>
      <PageHeader title="Projects" description="Every project reporting into an IITA program." />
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
                <TableCell>Data</TableCell>
                <TableCell sx={{ width: 180 }}>Progress</TableCell>
                <TableCell align="right">Budget used</TableCell>
                <TableCell>KPI status</TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {(projects.data?.content ?? []).map((project) => {
                const s = summaries.data?.get(project.id);
                const a = activities.data?.[project.id];
                return (
                  <TableRow key={project.id} hover>
                    <TableCell sx={{ maxWidth: 380 }}>
                      <Link
                        component={NextLink}
                        href={`/projects/${project.id}`}
                        underline="hover"
                        sx={{ fontWeight: 600 }}
                      >
                        {project.name}
                      </Link>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        {project.code}
                      </Typography>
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
                            href={`/programs/${id}`}
                            clickable
                          />
                        ))}
                        {s && s.programIds.length === 0 && "—"}
                      </Stack>
                    </TableCell>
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
                  </TableRow>
                );
              })}
              {projects.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={6}>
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
    </>
  );
}
