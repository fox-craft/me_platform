"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Box,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Typography,
} from "@mui/material";
import GridOnRoundedIcon from "@mui/icons-material/GridOnRounded";
import TableRowsRoundedIcon from "@mui/icons-material/TableRowsRounded";
import { formatNumber, isPercentUnit, yearsWithData } from "@/components/kpi/kpi-format";
import type { KpiTrend, TrendPoint } from "@/types/dashboard";
import type { Kpi } from "@/types/framework";

type View = "heatmap" | "numbers";

const LABEL_WIDTH = 260;
const CELL_WIDTH = 64;
/** Heatmap bands by share of target reached: green from 99%, yellow from 80%, red below. */
const BANDS = [
  { min: 0.99, color: "#1f8a4c", label: "99%+ of target" },
  { min: 0.8, color: "#d9a400", label: "80–98%" },
  { min: 0, color: "#c0392b", label: "0–79%" },
];

const byCode = (a: Kpi, b: Kpi) => a.code.localeCompare(b.code, undefined, { numeric: true });
const OTHER = "Other";

/** KPIs grouped by category (alphabetical, "Other" last), each group ordered by code. */
function byCategory(kpis: Kpi[]): { category: string; kpis: Kpi[] }[] {
  const groups = new Map<string, Kpi[]>();
  for (const kpi of [...kpis].sort(byCode)) {
    const category = kpi.category?.trim() || OTHER;
    groups.set(category, [...(groups.get(category) ?? []), kpi]);
  }
  return [...groups.entries()]
    .map(([category, list]) => ({ category, kpis: list }))
    .sort((a, b) => (a.category === OTHER ? 1 : b.category === OTHER ? -1 : a.category.localeCompare(b.category)));
}

const hasValue = (p: TrendPoint | undefined): p is TrendPoint & { value: number } =>
  !!p && p.outcomeCount > 0 && p.value != null;

/** The band colour for the share of target reached; null without a target. */
function bandColor(point: TrendPoint & { value: number }): string | null {
  if (point.target == null || point.target <= 0) return null;
  const ratio = point.value / point.target;
  return (BANDS.find((band) => ratio >= band.min) ?? BANDS[BANDS.length - 1]).color;
}

const compact = (value: number, unit?: string | null) =>
  isPercentUnit(unit)
    ? `${value.toLocaleString(undefined, { maximumFractionDigits: 0 })}%`
    : new Intl.NumberFormat(undefined, { notation: "compact", maximumFractionDigits: 1 }).format(value);

function detail(kpi: Kpi, year: number, point: TrendPoint | undefined): string {
  if (!hasValue(point)) return `${kpi.code} · ${year}: no data`;
  const parts = [`${kpi.code} · ${year}: achieved ${formatNumber(point.value, kpi.unit)}`];
  if (point.target != null) {
    const pct = point.target ? ` (${Math.round((point.value / point.target) * 100)}% of target)` : "";
    parts.push(`target ${formatNumber(point.target, kpi.unit)}${pct}`);
  } else {
    parts.push("no target");
  }
  return parts.join(" · ");
}

const kpiHref = (kpi: Kpi) => `/dashboard/compare?kpiId=${kpi.id}`;

function KpiLabel({ kpi }: { kpi: Kpi }) {
  return (
    <Typography
      variant="body2"
      component={NextLink}
      href={kpiHref(kpi)}
      title={`${kpi.name}: compare across programs and projects`}
      sx={{
        color: "text.primary",
        textDecoration: "none",
        lineHeight: 1.3,
        "&:hover": { color: "primary.main", textDecoration: "underline" },
      }}
    >
      <Box component="span" sx={{ display: "block", fontWeight: 600 }}>
        {kpi.code}
      </Box>
      <Box component="span" sx={{ display: "block", color: "text.secondary" }}>
        {kpi.name}
      </Box>
    </Typography>
  );
}

function Heatmap({
  groups,
  years,
  trends,
}: {
  groups: { category: string; kpis: Kpi[] }[];
  years: number[];
  trends: Map<string, KpiTrend> | undefined;
}) {
  const columns = `${LABEL_WIDTH}px repeat(${years.length}, minmax(${CELL_WIDTH}px, 1fr))`;
  return (
    <Box sx={{ overflowX: "auto" }}>
      <Box
        role="table"
        aria-label="KPI achievement by year"
        sx={{
          display: "grid",
          gridTemplateColumns: columns,
          gap: 0,
          minWidth: LABEL_WIDTH + years.length * CELL_WIDTH,
        }}
      >
        <Box role="row" sx={{ display: "contents" }}>
          <Box />
          {years.map((year) => (
            <Typography
              key={year}
              role="columnheader"
              variant="caption"
              color="text.secondary"
              sx={{ textAlign: "center", fontWeight: 600, pb: 0.5 }}
            >
              {year}
            </Typography>
          ))}
        </Box>
        {groups.map(({ category, kpis: inCategory }) => (
          <React.Fragment key={category}>
            <Typography role="row" variant="subtitle2" sx={{ gridColumn: "1 / -1", pt: 2, pb: 0.75, fontWeight: 700 }}>
              {category}
            </Typography>
            {inCategory.map((kpi) => {
              const points = new Map(trends?.get(kpi.id)?.points.map((p) => [p.year, p]));
              return (
                <Box key={kpi.id} role="row" sx={{ display: "contents" }}>
                  <Box role="rowheader" sx={{ alignSelf: "center", py: 0.25, pr: 1 }}>
                    <KpiLabel kpi={kpi} />
                  </Box>
                  {years.map((year) => {
                    const point = points.get(year);
                    const title = detail(kpi, year, point);
                    const color = hasValue(point) ? bandColor(point) : null;
                    return (
                      <Tooltip key={year} title={title} arrow>
                        <Box
                          role="cell"
                          aria-label={title}
                          component={NextLink}
                          href={kpiHref(kpi)}
                          sx={{
                            minHeight: 32,
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            px: 0.5,
                            typography: "caption",
                            fontWeight: 600,
                            textDecoration: "none",
                            color: color ? "#fff" : "text.secondary",
                            bgcolor: color ?? "action.hover",
                            "&:hover": { outline: "2px solid", outlineColor: "text.primary", outlineOffset: "-2px" },
                          }}
                        >
                          {hasValue(point) ? compact(point.value, kpi.unit) : ""}
                        </Box>
                      </Tooltip>
                    );
                  })}
                </Box>
              );
            })}
          </React.Fragment>
        ))}
      </Box>
    </Box>
  );
}

function Numbers({
  groups,
  years,
  trends,
}: {
  groups: { category: string; kpis: Kpi[] }[];
  years: number[];
  trends: Map<string, KpiTrend> | undefined;
}) {
  return (
    <TableContainer>
      <Table size="small" aria-label="KPI achievement and target by year">
        <TableHead>
          <TableRow>
            <TableCell sx={{ minWidth: LABEL_WIDTH }}>KPI</TableCell>
            {years.map((year) => (
              <TableCell key={year} align="right" sx={{ whiteSpace: "nowrap" }}>
                {year}
              </TableCell>
            ))}
          </TableRow>
        </TableHead>
        <TableBody>
          {groups.map(({ category, kpis: inCategory }) => (
            <React.Fragment key={category}>
              <TableRow>
                <TableCell colSpan={years.length + 1} sx={{ bgcolor: "action.hover", fontWeight: 700 }}>
                  {category}
                </TableCell>
              </TableRow>
              {inCategory.map((kpi) => {
                const points = new Map(trends?.get(kpi.id)?.points.map((p) => [p.year, p]));
                return (
                  <TableRow key={kpi.id} hover>
                    <TableCell>
                      <KpiLabel kpi={kpi} />
                    </TableCell>
                    {years.map((year) => {
                      const point = points.get(year);
                      return (
                        <TableCell
                          key={year}
                          align="right"
                          sx={{ whiteSpace: "nowrap" }}
                          title={detail(kpi, year, point)}
                        >
                          {hasValue(point) ? (
                            <>
                              <Box component="span" sx={{ fontWeight: 600 }}>
                                {compact(point.value, kpi.unit)}
                              </Box>
                              <Box component="span" sx={{ color: "text.secondary" }}>
                                {" / "}
                                {point.target != null ? compact(point.target, kpi.unit) : "–"}
                              </Box>
                            </>
                          ) : (
                            <Box component="span" sx={{ color: "text.disabled" }}>
                              –
                            </Box>
                          )}
                        </TableCell>
                      );
                    })}
                  </TableRow>
                );
              })}
            </React.Fragment>
          ))}
        </TableBody>
      </Table>
    </TableContainer>
  );
}

/**
 * Every KPI against every year with data, as achievement / target numbers or as a heatmap of the
 * achievement coloured by the share of target reached (green, yellow, red bands). A KPI's name
 * opens it in the compare tool.
 */
export function KpiPerformanceByYear({
  kpis,
  trends,
  loading,
}: {
  kpis: Kpi[];
  trends: Map<string, KpiTrend> | undefined;
  loading: boolean;
}) {
  const [view, setView] = React.useState<View>("heatmap");
  const years = React.useMemo(() => yearsWithData(trends?.values()).reverse(), [trends]);
  const groups = React.useMemo(() => byCategory(kpis), [kpis]);

  if (loading) return <Skeleton variant="rounded" height={320} />;
  if (groups.length === 0 || years.length === 0) {
    return (
      <Typography variant="body2" color="text.secondary">
        No KPI data to chart yet.
      </Typography>
    );
  }

  return (
    <Stack spacing={1.5}>
      <Stack direction="row" sx={{ gap: 2, flexWrap: "wrap", alignItems: "center", justifyContent: "space-between" }}>
        <ToggleButtonGroup
          size="small"
          exclusive
          value={view}
          onChange={(_, next: View | null) => next && setView(next)}
          aria-label="Show performance as"
        >
          <ToggleButton value="heatmap" aria-label="Heatmap">
            <GridOnRoundedIcon fontSize="small" sx={{ mr: 0.75 }} />
            Heatmap
          </ToggleButton>
          <ToggleButton value="numbers" aria-label="Numbers">
            <TableRowsRoundedIcon fontSize="small" sx={{ mr: 0.75 }} />
            Numbers
          </ToggleButton>
        </ToggleButtonGroup>
        {view === "heatmap" ? (
          <Stack direction="row" sx={{ gap: 2, flexWrap: "wrap", alignItems: "center" }}>
            {BANDS.map((band) => (
              <Stack key={band.label} direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
                <Box sx={{ width: 12, height: 12, bgcolor: band.color }} />
                <Typography variant="caption" color="text.secondary">
                  {band.label}
                </Typography>
              </Stack>
            ))}
            <Stack direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
              <Box
                sx={{ width: 12, height: 12, bgcolor: "action.hover", border: "1px solid", borderColor: "divider" }}
              />
              <Typography variant="caption" color="text.secondary">
                no target or data
              </Typography>
            </Stack>
          </Stack>
        ) : (
          <Typography variant="caption" color="text.secondary">
            achieved / target
          </Typography>
        )}
      </Stack>
      {view === "heatmap" ? (
        <Heatmap groups={groups} years={years} trends={trends} />
      ) : (
        <Numbers groups={groups} years={years} trends={trends} />
      )}
    </Stack>
  );
}
