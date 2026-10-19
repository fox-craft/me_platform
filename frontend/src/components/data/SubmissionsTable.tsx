"use client";

import * as React from "react";
import {
  Alert,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  Typography,
} from "@mui/material";
import { useSubmissions } from "@/lib/data/queries";
import { errorMessage } from "@/lib/notify";
import { usePermissions } from "@/lib/permissions";

const MAX_COLUMNS = 40;
/** Kobo's own fields worth showing; the rest of the underscore fields are bookkeeping. */
const KEEP_META = new Set(["_id", "_uuid", "_submission_time", "_submitted_by"]);

const bareName = (path: string) => path.slice(path.lastIndexOf("/") + 1);

function show(value: unknown): string {
  if (value == null) return "";
  return typeof value === "object" ? JSON.stringify(value) : String(value);
}

/**
 * A dump's submissions, paged by the server. Submissions have no fixed shape (they follow the
 * survey), so the columns are the questions answered on the shown page. With `outcomeId` only
 * the submissions that outcome was computed from are listed.
 */
export function SubmissionsTable(props: { logId: string; outcomeId?: string | null }) {
  // raw records can carry personal information: nothing is requested or shown without the right to see it
  const { rawDataRestriction } = usePermissions();
  if (rawDataRestriction) return <Alert severity="info">{rawDataRestriction}</Alert>;
  return <Submissions {...props} />;
}

function Submissions({ logId, outcomeId = null }: { logId: string; outcomeId?: string | null }) {
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(10);
  const submissions = useSubmissions(logId, outcomeId, page, size);

  const rows = React.useMemo(() => submissions.data?.content ?? [], [submissions.data]);
  const columns = React.useMemo(() => {
    const keys = new Set<string>();
    rows.forEach((row) =>
      Object.keys(row).forEach((key) => {
        if (!key.startsWith("_") || KEEP_META.has(key)) keys.add(key);
      }),
    );
    return [...keys].slice(0, MAX_COLUMNS);
  }, [rows]);

  if (submissions.isError) return <Alert severity="warning">{errorMessage(submissions.error)}</Alert>;

  return (
    <>
      {submissions.isFetching && <LinearProgress />}
      <TableContainer sx={{ maxHeight: 420 }}>
        <Table size="small" stickyHeader sx={{ "& th, & td": { px: 1, py: 0.5, fontSize: 12 } }}>
          <TableHead>
            <TableRow>
              <TableCell>#</TableCell>
              {columns.map((key) => (
                <TableCell key={key} title={key} sx={{ whiteSpace: "nowrap", fontWeight: 700 }}>
                  {bareName(key)}
                </TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row, i) => (
              <TableRow key={show(row._id ?? row._uuid) || i} hover>
                <TableCell>{page * size + i + 1}</TableCell>
                {columns.map((key) => (
                  <TableCell
                    key={key}
                    title={show(row[key])}
                    sx={{ maxWidth: 180, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}
                  >
                    {show(row[key])}
                  </TableCell>
                ))}
              </TableRow>
            ))}
            {submissions.data && rows.length === 0 && (
              <TableRow>
                <TableCell colSpan={columns.length + 1}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 3, textAlign: "center" }}>
                    {outcomeId
                      ? "No submissions in this data log match the outcome's block, period, area and disaggregate."
                      : "This data log has no submissions."}
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      <TablePagination
        component="div"
        count={submissions.data?.totalElements ?? 0}
        page={page}
        rowsPerPage={size}
        onPageChange={(_, p) => setPage(p)}
        onRowsPerPageChange={(e) => {
          setSize(parseInt(e.target.value, 10));
          setPage(0);
        }}
        rowsPerPageOptions={[10, 25, 50]}
        labelRowsPerPage="Submissions per page"
      />
    </>
  );
}
