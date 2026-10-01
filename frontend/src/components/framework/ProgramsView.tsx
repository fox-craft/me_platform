"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Button,
  Card,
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
import HubRoundedIcon from "@mui/icons-material/HubRounded";
import InsightsRoundedIcon from "@mui/icons-material/InsightsRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { KpiStatusDots } from "@/components/kpi/KpiStatusDots";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { ProgramFormDialog } from "./ProgramFormDialog";
import { ProgramKpisDialog } from "./ProgramKpisDialog";
import { ProgressBar } from "./shared";
import { useProgramSummaries } from "@/lib/dashboard/queries";
import { meanProgress } from "@/lib/dashboard/progress";
import { useActivitySummaries, useDeleteProgram, usePrograms } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { useDebounced } from "@/lib/use-debounced";
import { usePermissions } from "@/lib/permissions";
import type { ProgramSummary } from "@/types/dashboard";
import type { Program } from "@/types/framework";

/** select: summaries keyed by program id. */
const byProgramId = (list: ProgramSummary[]) => new Map(list.map((p) => [p.programId, p]));

/**
 * Programs of the framework: their projects, KPI status, years with data and activity progress,
 * and the KPIs each reports.
 */
export function ProgramsView() {
  const { has } = usePermissions();
  const [search, setSearch] = React.useState("");
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(25);
  const programs = usePrograms({ search: useDebounced(search), page, size });
  const summaries = useProgramSummaries({}, { select: byProgramId });
  // one request for the activity summaries of every project on the page
  const projectIds = [
    ...new Set((programs.data?.content ?? []).flatMap((p) => summaries.data?.get(p.id)?.projectIds ?? [])),
  ].sort();
  const activities = useActivitySummaries(projectIds);
  const owners = useEntityTree({ select: entityNames });
  const deleteProgram = useDeleteProgram();
  const [form, setForm] = React.useState<{ program: Program | null } | null>(null);
  const [kpisOf, setKpisOf] = React.useState<Program | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  return (
    <>
      <PageHeader
        title="Programs"
        description="Create and configure programs and the KPIs they report, with their projects and progress."
        action={
          has("programs:create") && (
            <Button variant="contained" startIcon={<AddRoundedIcon />} onClick={() => setForm({ program: null })}>
              New program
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
        {(programs.isFetching || summaries.isFetching || activities.isFetching) && <LinearProgress />}
        {programs.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {programs.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Program</TableCell>
                <TableCell>Owner</TableCell>
                <TableCell>Duration</TableCell>
                <TableCell align="right">Projects</TableCell>
                <TableCell>KPIs</TableCell>
                <TableCell sx={{ width: 200 }}>Activity progress</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {(programs.data?.content ?? []).map((program) => {
                const s = summaries.data?.get(program.id);
                const { progress, withActivities } = meanProgress(s?.projectIds ?? [], activities.data);
                return (
                  <TableRow key={program.id} hover>
                    <TableCell sx={{ maxWidth: 420 }}>
                      <Link
                        component={NextLink}
                        href={`/admin/framework/programs/${program.id}`}
                        underline="hover"
                        sx={{ fontWeight: 600 }}
                      >
                        {program.name}
                      </Link>
                      <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        {program.code}
                        {program.summary ? ` · ${program.summary}` : ""}
                      </Typography>
                    </TableCell>
                    <TableCell>{(program.ownerEntityId && owners.data?.[program.ownerEntityId]) || "—"}</TableCell>
                    <TableCell>
                      <Typography variant="caption" color="text.secondary">
                        {s ? (yearsLabel(s.firstYear, s.lastYear) ?? "no data yet") : "—"}
                      </Typography>
                    </TableCell>
                    <TableCell align="right" className="tabular-nums">
                      {s ? s.projects : "—"}
                    </TableCell>
                    <TableCell>
                      {s ? (
                        <Stack spacing={0.5}>
                          <Typography variant="caption" color="text.secondary">
                            {s.kpis} KPIs
                          </Typography>
                          <KpiStatusDots onTrack={s.onTrack} atRisk={s.atRisk} offTrack={s.offTrack} />
                        </Stack>
                      ) : (
                        "—"
                      )}
                    </TableCell>
                    <TableCell>
                      {progress != null ? (
                        <Tooltip title={`Mean of ${withActivities} project(s) with activities`}>
                          <span>
                            <ProgressBar value={progress} />
                          </span>
                        </Tooltip>
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          no activities
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      {has("dashboard:program-kpis:view") && (
                        <Tooltip title="View dashboard">
                          <IconButton size="small" component={NextLink} href={`/dashboard/programs/${program.id}`}>
                            <InsightsRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      <Tooltip title="KPIs">
                        <IconButton size="small" onClick={() => setKpisOf(program)}>
                          <HubRoundedIcon fontSize="small" />
                        </IconButton>
                      </Tooltip>
                      {has("programs:edit") && (
                        <Tooltip title="Edit">
                          <IconButton size="small" onClick={() => setForm({ program })}>
                            <EditRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      {has("programs:delete") && (
                        <Tooltip title="Delete">
                          <IconButton
                            size="small"
                            onClick={() =>
                              setConfirm({
                                title: `Delete ${program.code}?`,
                                message: "Its KPI links go too; recorded outcomes are kept.",
                                confirmLabel: "Delete",
                                destructive: true,
                                onConfirm: () => deleteProgram.mutateAsync(program).catch(() => {}),
                              })
                            }
                          >
                            <DeleteOutlineRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                    </TableCell>
                  </TableRow>
                );
              })}
              {programs.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>
                    <Typography variant="body2" color="text.secondary" sx={{ py: 3, textAlign: "center" }}>
                      No programs found.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={programs.data?.totalElements ?? 0}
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
        <ProgramFormDialog key={form.program?.id ?? "new"} program={form.program} onClose={() => setForm(null)} />
      )}
      {kpisOf && (
        <ProgramKpisDialog
          key={kpisOf.id}
          program={kpisOf}
          canEdit={has("mappings:edit")}
          onClose={() => setKpisOf(null)}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}
