"use client";

import * as React from "react";
import {
  Alert,
  Box,
  Card,
  Checkbox,
  Chip,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TableSortLabel,
  Typography,
} from "@mui/material";
import { OutcomeStatusChip } from "./outcome-status";
import { CountryFlag } from "@/components/geo/CountryFlag";
import { formatNumber } from "@/components/kpi/kpi-format";
import { toOutcomeFilter, useDashboardFilters } from "@/lib/dashboard/filters";
import { useOutcomes, type SortState } from "@/lib/data/queries";
import type { KpiOutcomeRow } from "@/types/dashboard";

interface Column {
  id: string;
  label: string;
  /** Spring sort property; omitted = not sortable */
  sort?: string;
  align?: "right";
  /** width in px: fixed columns stay narrow, `wrap` ones may break onto several lines */
  width?: number;
  wrap?: boolean;
  render: (row: KpiOutcomeRow) => React.ReactNode;
}

const period = (r: KpiOutcomeRow) =>
  [r.period.year, r.period.quarter, r.period.month ? `M${r.period.month}` : null].filter(Boolean).join(" ");

const COLUMNS: Column[] = [
  { id: "period", label: "Period", sort: "period.year", width: 80, render: period },
  {
    id: "kpi",
    label: "KPI",
    sort: "kpi.code",
    width: 340,
    wrap: true,
    render: (r) => (
      <Typography variant="caption" sx={{ lineHeight: 1.3, display: "block" }}>
        <b>{r.kpi.code}</b>
        <Box component="span" sx={{ color: "text.secondary" }}>
          {" · "}
          {r.kpi.name}
        </Box>
      </Typography>
    ),
  },
  { id: "program", label: "Program", sort: "program.code", width: 90, wrap: true, render: (r) => r.program?.code ?? "–" },
  { id: "project", label: "Project", sort: "project.code", width: 110, wrap: true, render: (r) => r.project?.code ?? "–" },
  {
    id: "country",
    label: "Country",
    sort: "admin.admin0En",
    width: 110,
    wrap: true,
    render: (r) =>
      r.admin?.admin0En ? (
        <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
          <span style={{ flex: "none", display: "inline-flex" }}>
            <CountryFlag country={r.admin.admin0En} width={16} />
          </span>
          <span>{r.admin.admin0En}</span>
        </span>
      ) : (
        "–"
      ),
  },
  { id: "region", label: "Region", sort: "admin.region", width: 80, wrap: true, render: (r) => r.admin?.region ?? "–" },
  {
    id: "disaggregate",
    label: "Disaggregate",
    width: 100,
    wrap: true,
    render: (r) => {
      const entries = Object.entries(r.disaggregate ?? {});
      return entries.length ? entries.map(([k, v]) => `${k}: ${v}`).join(", ") : "Total";
    },
  },
  {
    id: "value",
    label: "Value",
    sort: "value",
    align: "right",
    width: 70,
    // a reviewed outcome the data now disagrees with shows what it would be
    render: (r) =>
      r.pendingValue == null ? formatNumber(r.value) : `${formatNumber(r.value)} (data: ${formatNumber(r.pendingValue)})`,
  },
  {
    id: "progress",
    label: "Progress",
    sort: "trend.progress",
    align: "right",
    width: 90,
    render: (r) => (r.trend?.progress != null ? `${r.trend.progress.toFixed(1)}%` : "–"),
  },
  {
    id: "onTrack",
    label: "On track",
    sort: "onTrack",
    render: (r) =>
      r.onTrack == null ? (
        "–"
      ) : (
        <Chip size="small" color={r.onTrack ? "success" : "error"} variant="outlined" label={r.onTrack ? "Yes" : "No"} />
      ),
  },
  {
    id: "status",
    label: "Status",
    sort: "status",
    render: (r) => <OutcomeStatusChip status={r.status} />,
  },
];

export interface OutcomeSelection {
  selected: ReadonlySet<string>;
  onChange: (selected: Set<string>) => void;
}

/**
 * The raw outcomes feeding the KPI dashboards, as a table paged, sorted and filtered by the
 * server (GET /v2/outcomes, Spring pagination) with the dashboard's shared filters. The
 * management page adds a checkbox column (`selection`, kept across pages) and an actions
 * column (`actions`, rendered per row).
 */
export function OutcomesTable({
  selection,
  actions,
}: {
  selection?: OutcomeSelection;
  actions?: (row: KpiOutcomeRow) => React.ReactNode;
}) {
  const { filters } = useDashboardFilters();
  const filter = React.useMemo(() => toOutcomeFilter(filters), [filters]);
  const filterKey = JSON.stringify(filter);

  // The page belongs to the filter it was picked under: a different filter starts at page 0.
  const [pageState, setPageState] = React.useState({ key: filterKey, page: 0 });
  const page = pageState.key === filterKey ? pageState.page : 0;
  const [size, setSize] = React.useState(50);
  const [sort, setSort] = React.useState<SortState>({ field: "period.year", dir: "desc" });

  const outcomes = useOutcomes(filter, page, size, sort);
  const setPage = (p: number) => setPageState({ key: filterKey, page: p });

  const pageIds = outcomes.data?.content.map((r) => r.id) ?? [];
  const selectedOnPage = selection ? pageIds.filter((id) => selection.selected.has(id)).length : 0;
  const toggleRow = (id: string) => {
    if (!selection) return;
    const next = new Set(selection.selected);
    if (!next.delete(id)) next.add(id);
    selection.onChange(next);
  };
  const togglePage = () => {
    if (!selection) return;
    const next = new Set(selection.selected);
    pageIds.forEach((id) => (selectedOnPage === pageIds.length ? next.delete(id) : next.add(id)));
    selection.onChange(next);
  };

  const toggleSort = (field: string) => {
    setSort((s) => ({ field, dir: s.field === field && s.dir === "asc" ? "desc" : "asc" }));
    setPage(0);
  };

  return (
    <Card>
      {outcomes.isFetching && <LinearProgress />}
      {outcomes.isError && (
        <Alert severity="error" sx={{ m: 2 }}>
          {outcomes.error.message}
        </Alert>
      )}
      <TableContainer sx={{ maxHeight: "calc(100vh - 300px)", minHeight: 300 }}>
        <Table size="small" stickyHeader sx={{ "& th, & td": { px: 1, py: 0.75, fontSize: 13 } }}>
          <TableHead>
            <TableRow>
              {selection && (
                <TableCell padding="checkbox">
                  <Checkbox
                    size="small"
                    checked={pageIds.length > 0 && selectedOnPage === pageIds.length}
                    indeterminate={selectedOnPage > 0 && selectedOnPage < pageIds.length}
                    onChange={togglePage}
                    slotProps={{ input: { "aria-label": "Select all outcomes on this page" } }}
                  />
                </TableCell>
              )}
              {COLUMNS.map((c) => (
                <TableCell
                  key={c.id}
                  align={c.align}
                  sortDirection={sort.field === c.sort ? sort.dir : false}
                  sx={{ whiteSpace: "nowrap", fontWeight: 700, width: c.width, minWidth: c.width }}
                >
                  {c.sort ? (
                    <TableSortLabel
                      active={sort.field === c.sort}
                      direction={sort.field === c.sort ? sort.dir : "asc"}
                      onClick={() => toggleSort(c.sort!)}
                    >
                      {c.label}
                    </TableSortLabel>
                  ) : (
                    c.label
                  )}
                </TableCell>
              ))}
              {actions && <TableCell align="right" sx={{ fontWeight: 700 }}>Actions</TableCell>}
            </TableRow>
          </TableHead>
          <TableBody>
            {outcomes.data?.content.map((row) => (
              <TableRow key={row.id} hover selected={selection?.selected.has(row.id)}>
                {selection && (
                  <TableCell padding="checkbox">
                    <Checkbox
                      size="small"
                      checked={selection.selected.has(row.id)}
                      onChange={() => toggleRow(row.id)}
                      slotProps={{ input: { "aria-label": "Select outcome" } }}
                    />
                  </TableCell>
                )}
                {COLUMNS.map((c) => (
                  <TableCell key={c.id} align={c.align} sx={{ whiteSpace: c.wrap ? "normal" : "nowrap", verticalAlign: "top", minWidth: c.width }}>
                    {c.render(row)}
                  </TableCell>
                ))}
                {actions && (
                  <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                    {actions(row)}
                  </TableCell>
                )}
              </TableRow>
            ))}
            {outcomes.data?.content.length === 0 && (
              <TableRow>
                <TableCell colSpan={COLUMNS.length + (selection ? 1 : 0) + (actions ? 1 : 0)} align="center" sx={{ py: 6, color: "text.secondary" }}>
                  No outcomes match these filters.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      <TablePagination
        component="div"
        count={outcomes.data?.totalElements ?? 0}
        page={page}
        rowsPerPage={size}
        onPageChange={(_, p) => setPage(p)}
        onRowsPerPageChange={(e) => {
          setSize(parseInt(e.target.value, 10));
          setPage(0);
        }}
        rowsPerPageOptions={[25, 50, 100, 200]}
      />
    </Card>
  );
}
