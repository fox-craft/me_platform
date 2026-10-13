"use client";

import * as React from "react";
import {
  Alert,
  Box,
  Card,
  Divider,
  Drawer,
  IconButton,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TableSortLabel,
  Tooltip,
  Typography,
} from "@mui/material";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import VisibilityRoundedIcon from "@mui/icons-material/VisibilityRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { SubmissionsTable } from "./SubmissionsTable";
import { useDataLogs, type SortState } from "@/lib/data/queries";
import { errorMessage } from "@/lib/notify";
import { usePermissions } from "@/lib/permissions";
import type { DataLogSummary } from "@/types/dashboard";

const when = (date?: string | null) => (date ? new Date(date).toLocaleString() : "—");

interface Column {
  id: string;
  label: string;
  sort?: string;
  align?: "right";
  render: (log: DataLogSummary) => React.ReactNode;
}

const COLUMNS: Column[] = [
  { id: "synced", label: "Last synced", sort: "createdDate", render: (l) => when(l.createdDate) },
  { id: "program", label: "Program", render: (l) => l.programCode ?? "—" },
  { id: "project", label: "Project", render: (l) => l.projectCode ?? "—" },
  {
    id: "asset",
    label: "Form (asset)",
    sort: "assetUid",
    render: (l) => <span style={{ fontFamily: "monospace" }}>{l.assetUid}</span>,
  },
  { id: "count", label: "Submissions", sort: "submissionCount", align: "right", render: (l) => l.submissionCount?.toLocaleString() ?? "—" },
];

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Box sx={{ minWidth: 0 }}>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="body2" component="div" sx={{ fontWeight: 500, overflowWrap: "anywhere" }}>
        {children ?? "—"}
      </Typography>
    </Box>
  );
}

/** One data log in a side drawer: its details and all of its submissions (server paged). */
function DataLogDrawer({ log, onClose }: { log: DataLogSummary | null; onClose: () => void }) {
  const { has } = usePermissions();
  return (
    <Drawer anchor="right" open={!!log} onClose={onClose} slotProps={{ paper: { sx: { width: { xs: "100%", md: 920 } } } }}>
      {log && (
        <Box sx={{ p: { xs: 2, sm: 3 }, display: "flex", flexDirection: "column", gap: 2.5 }}>
          <Box sx={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 1 }}>
            <Box>
              <Typography variant="overline" color="text.secondary">
                Data log
              </Typography>
              <Typography variant="h6" sx={{ lineHeight: 1.25 }}>
                {[log.projectCode, log.assetUid].filter(Boolean).join(" · ")}
              </Typography>
            </Box>
            <IconButton onClick={onClose} aria-label="Close">
              <CloseRoundedIcon />
            </IconButton>
          </Box>
          <Box sx={{ display: "grid", gap: 2, gridTemplateColumns: { xs: "repeat(2, 1fr)", sm: "repeat(3, 1fr)" } }}>
            <Field label="Last synced">{when(log.createdDate)}</Field>
            <Field label="Submissions">{log.submissionCount?.toLocaleString()}</Field>
            <Field label="Program">{log.programCode}</Field>
            <Field label="Project">{log.projectCode}</Field>
            <Field label="Form (asset)">{log.assetUid}</Field>
            <Field label="Data log id">{log.id}</Field>
          </Box>
          <Divider />
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            Submissions
          </Typography>
          {has("data:sensitive:view") ? (
            <SubmissionsTable key={log.id} logId={log.id} />
          ) : (
            <Alert severity="info">Submissions are beneficiary records: viewing them needs the sensitive data permission.</Alert>
          )}
        </Box>
      )}
    </Drawer>
  );
}

/**
 * The data logs (one dump per sync of a project's Kobo form): when each was last synced and how
 * many submissions it holds, server paged and sorted, each opening in a drawer.
 */
export function DataLogsView() {
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(25);
  const [sort, setSort] = React.useState<SortState>({ field: "createdDate", dir: "desc" });
  const [open, setOpen] = React.useState<DataLogSummary | null>(null);
  const logs = useDataLogs(page, size, sort);

  return (
    <>
      <PageHeader
        title="Data logs"
        description="Each sync of a project's Kobo form lands as a data log. See when they were last synced and what they hold."
      />
      <Card>
        {logs.isFetching && <LinearProgress />}
        {logs.isError && (
          <Alert severity="error" sx={{ m: 2 }}>
            {errorMessage(logs.error)}
          </Alert>
        )}
        <TableContainer>
          <Table size="small">
            <TableHead>
              <TableRow>
                {COLUMNS.map((c) => (
                  <TableCell key={c.id} align={c.align} sortDirection={sort.field === c.sort ? sort.dir : false} sx={{ fontWeight: 700, whiteSpace: "nowrap" }}>
                    {c.sort ? (
                      <TableSortLabel
                        active={sort.field === c.sort}
                        direction={sort.field === c.sort ? sort.dir : "asc"}
                        onClick={() => {
                          setSort((s) => ({ field: c.sort!, dir: s.field === c.sort && s.dir === "asc" ? "desc" : "asc" }));
                          setPage(0);
                        }}
                      >
                        {c.label}
                      </TableSortLabel>
                    ) : (
                      c.label
                    )}
                  </TableCell>
                ))}
                <TableCell align="right" sx={{ fontWeight: 700 }}>
                  Actions
                </TableCell>
              </TableRow>
            </TableHead>
            <TableBody>
              {logs.data?.content.map((log) => (
                <TableRow key={log.id} hover onClick={() => setOpen(log)} sx={{ cursor: "pointer" }}>
                  {COLUMNS.map((c) => (
                    <TableCell key={c.id} align={c.align} sx={{ whiteSpace: "nowrap" }}>
                      {c.render(log)}
                    </TableCell>
                  ))}
                  <TableCell align="right">
                    <Tooltip title="View">
                      <IconButton size="small" onClick={() => setOpen(log)}>
                        <VisibilityRoundedIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                </TableRow>
              ))}
              {logs.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={COLUMNS.length + 1} align="center" sx={{ py: 6, color: "text.secondary" }}>
                    No data logs yet.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={logs.data?.totalElements ?? 0}
          page={page}
          rowsPerPage={size}
          onPageChange={(_, p) => setPage(p)}
          onRowsPerPageChange={(e) => {
            setSize(parseInt(e.target.value, 10));
            setPage(0);
          }}
          rowsPerPageOptions={[25, 50, 100]}
        />
      </Card>
      <DataLogDrawer log={open} onClose={() => setOpen(null)} />
    </>
  );
}
