"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Card,
  IconButton,
  InputAdornment,
  LinearProgress,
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
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { ProgramFormDialog } from "./ProgramFormDialog";
import { ProgramKpisDialog } from "./ProgramKpisDialog";
import { useDeleteProgram, usePrograms } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { useDebounced } from "@/lib/use-debounced";
import { usePermissions } from "@/lib/permissions";
import type { Program } from "@/types/framework";

/** Programs of the framework, and the KPIs each reports. */
export function ProgramsView() {
  const { has } = usePermissions();
  const [search, setSearch] = React.useState("");
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(25);
  const programs = usePrograms({ search: useDebounced(search), page, size });
  const owners = useEntityTree({ select: entityNames });
  const deleteProgram = useDeleteProgram();
  const [form, setForm] = React.useState<{ program: Program | null } | null>(null);
  const [kpisOf, setKpisOf] = React.useState<Program | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  return (
    <>
      <PageHeader
        title="Programs"
        description="Create and configure programs and the KPIs they report."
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
        {programs.isFetching && <LinearProgress />}
        {programs.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {programs.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>Code</TableCell>
                <TableCell>Program</TableCell>
                <TableCell>Owner</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {(programs.data?.content ?? []).map((program) => (
                <TableRow key={program.id} hover>
                  <TableCell sx={{ fontWeight: 600 }}>{program.code}</TableCell>
                  <TableCell>
                    <Typography variant="body2">{program.name}</Typography>
                    {program.summary && (
                      <Typography variant="caption" color="text.secondary">
                        {program.summary}
                      </Typography>
                    )}
                  </TableCell>
                  <TableCell>{(program.ownerEntityId && owners.data?.[program.ownerEntityId]) || "—"}</TableCell>
                  <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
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
              ))}
              {programs.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={4}>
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
