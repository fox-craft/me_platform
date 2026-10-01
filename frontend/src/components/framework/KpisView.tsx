"use client";

import * as React from "react";
import NextLink from "next/link";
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
import CompareArrowsRoundedIcon from "@mui/icons-material/CompareArrowsRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import SearchRoundedIcon from "@mui/icons-material/SearchRounded";
import { PageHeader } from "@/components/common/PageHeader";
import {
  ConfirmDialog,
  type ConfirmOptions,
} from "@/components/common/ConfirmDialog";
import { StatusChip } from "@/components/common/StatusChip";
import {
  byKpiId,
  formatNumber,
  headline,
  isPercentUnit,
} from "@/components/kpi/kpi-format";
import { KpiFormDialog } from "./KpiFormDialog";
import { useKpiTrends } from "@/lib/dashboard/queries";
import { useDeleteKpi, useKpis } from "@/lib/framework/queries";
import { useDebounced } from "@/lib/use-debounced";
import { usePermissions } from "@/lib/permissions";
import { KPI_STATUS_LABELS } from "@/types/dashboard";
import { AGGREGATION_LABELS, type Kpi } from "@/types/framework";

const NO_FILTER = {};

/** The KPI framework: every indicator programs and projects report against, with where each stands. */
export function KpisView() {
  const { has } = usePermissions();
  const [search, setSearch] = React.useState("");
  const [page, setPage] = React.useState(0);
  const [size, setSize] = React.useState(50);
  const kpis = useKpis({ search: useDebounced(search), page, size });
  // one request for the institution-level trends of the page's KPIs
  const ids = (kpis.data?.content ?? []).map((k) => k.id);
  const trends = useKpiTrends(ids, NO_FILTER, "YEARS", { select: byKpiId });
  const deleteKpi = useDeleteKpi();
  const [form, setForm] = React.useState<{ kpi: Kpi | null } | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  return (
    <>
      <PageHeader
        title="KPI framework"
        description="Define and maintain the indicators programs and projects report against."
        action={
          has("kpis:create") && (
            <Button
              variant="contained"
              startIcon={<AddRoundedIcon />}
              onClick={() => setForm({ kpi: null })}
            >
              New KPI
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
        {(kpis.isFetching || trends.isFetching) && <LinearProgress />}
        {kpis.error && (
          <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
            {kpis.error.message}
          </Alert>
        )}
        <TableContainer>
          <Table>
            <TableHead>
              <TableRow>
                <TableCell>KPI</TableCell>
                <TableCell>Category</TableCell>
                <TableCell>Aggregation</TableCell>
                <TableCell align="right">Latest value</TableCell>
                <TableCell>Status</TableCell>
                <TableCell>Visibility</TableCell>
                <TableCell align="right" />
              </TableRow>
            </TableHead>
            <TableBody>
              {(kpis.data?.content ?? []).map((kpi) => {
                const point = headline(trends.data?.get(kpi.id));
                return (
                  <TableRow key={kpi.id} hover>
                    <TableCell sx={{ maxWidth: 420 }}>
                      <Link
                        component={NextLink}
                        href={`/admin/framework/kpis/${kpi.id}`}
                        underline="hover"
                        sx={{ fontWeight: 600 }}
                      >
                        {kpi.name}
                      </Link>
                      <Typography
                        variant="caption"
                        color="text.secondary"
                        sx={{ display: "block" }}
                        noWrap
                      >
                        {kpi.code}
                        {kpi.details ? ` · ${kpi.details}` : ""}
                      </Typography>
                    </TableCell>
                    <TableCell>{kpi.category || "—"}</TableCell>
                    <TableCell>
                      {AGGREGATION_LABELS[kpi.aggregationMethod]}
                    </TableCell>
                    <TableCell
                      align="right"
                      className="tabular-nums"
                      sx={{ whiteSpace: "nowrap" }}
                    >
                      {point?.value != null ? (
                        <>
                          <Typography
                            variant="body2"
                            component="span"
                            sx={{ fontWeight: 700 }}
                          >
                            {formatNumber(point.value, kpi.unit)}
                          </Typography>{" "}
                          <Typography variant="caption" color="text.secondary">
                            {isPercentUnit(kpi.unit)
                              ? ""
                              : `${kpi.unit ?? ""} · `}
                            {point.year}
                          </Typography>
                        </>
                      ) : (
                        <Typography variant="caption" color="text.secondary">
                          no data yet
                        </Typography>
                      )}
                    </TableCell>
                    <TableCell>
                      {trends.data ? (
                        <StatusChip
                          status={
                            KPI_STATUS_LABELS[point?.status ?? "NO_TARGET"]
                          }
                        />
                      ) : (
                        "—"
                      )}
                    </TableCell>
                    <TableCell>
                      <Stack
                        direction="row"
                        sx={{ gap: 0.5, flexWrap: "wrap" }}
                      >
                        {kpi.donorRelevant && (
                          <Chip size="small" label="Donor" variant="outlined" />
                        )}
                        {kpi.sensitive && (
                          <Chip
                            size="small"
                            label="Sensitive"
                            color="warning"
                            variant="outlined"
                          />
                        )}
                      </Stack>
                    </TableCell>
                    <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                      {has("dashboard:institutional-kpis:view") && (
                        <Tooltip title="Compare across programs and projects">
                          <IconButton
                            size="small"
                            component={NextLink}
                            href={`/dashboard/institutional-kpis/compare?kpiId=${kpi.id}`}
                          >
                            <CompareArrowsRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      {has("kpis:edit") && (
                        <Tooltip title="Edit">
                          <IconButton
                            size="small"
                            onClick={() => setForm({ kpi })}
                          >
                            <EditRoundedIcon fontSize="small" />
                          </IconButton>
                        </Tooltip>
                      )}
                      {has("kpis:delete") && (
                        <Tooltip title="Delete">
                          <IconButton
                            size="small"
                            onClick={() =>
                              setConfirm({
                                title: `Delete ${kpi.code}?`,
                                message:
                                  "Programs and projects linked to it keep their history but can no longer use it.",
                                confirmLabel: "Delete",
                                destructive: true,
                                onConfirm: () =>
                                  deleteKpi.mutateAsync(kpi).catch(() => {}),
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
              {kpis.data?.content.length === 0 && (
                <TableRow>
                  <TableCell colSpan={7}>
                    <Typography
                      variant="body2"
                      color="text.secondary"
                      sx={{ py: 3, textAlign: "center" }}
                    >
                      No KPIs found.
                    </Typography>
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </TableContainer>
        <TablePagination
          component="div"
          count={kpis.data?.totalElements ?? 0}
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
      {form && (
        <KpiFormDialog
          key={form.kpi?.id ?? "new"}
          kpi={form.kpi}
          onClose={() => setForm(null)}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}
