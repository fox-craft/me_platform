"use client";

import * as React from "react";
import {
  Card,
  Skeleton,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableRow,
  Tooltip,
  Typography,
  useTheme,
} from "@mui/material";
import { StatusChip } from "@/components/common/StatusChip";
import { KpiBreakdown } from "./KpiBreakdown";
import { KpiTrendChart } from "./KpiTrendChart";
import { Sparkline } from "./Sparkline";
import { formatNumber, headline, isPercentUnit, series } from "./kpi-format";
import { KPI_STATUS_LABELS, type KpiTrend, type OutcomeFilter } from "@/types/dashboard";

function KpiTableRow({
  trend,
  selected,
  onSelect,
  lineColor,
}: {
  trend: KpiTrend;
  selected: boolean;
  onSelect: () => void;
  lineColor: string;
}) {
  const point = headline(trend);
  return (
    <TableRow hover selected={selected} onClick={onSelect} sx={{ cursor: "pointer" }}>
      <TableCell sx={{ border: 0 }}>
        <Typography variant="caption" color="text.disabled" sx={{ whiteSpace: "nowrap" }}>
          {trend.kpiCode}
        </Typography>
      </TableCell>
      <TableCell sx={{ border: 0 }}>
        <Typography variant="body2">{trend.kpiName}</Typography>
        {point && (
          <Typography variant="caption" color="text.secondary">
            {point.year}
          </Typography>
        )}
      </TableCell>
      <TableCell sx={{ border: 0 }} align="right">
        {point?.value != null ? (
          <>
            <Typography variant="body2" sx={{ fontWeight: 700 }} className="tabular-nums" component="span">
              {formatNumber(point.value, trend.unit)}
            </Typography>{" "}
            <Typography variant="caption" color="text.secondary">
              {isPercentUnit(trend.unit) ? "" : (trend.unit ?? "")}
            </Typography>
          </>
        ) : (
          <Typography variant="caption" color="text.secondary">
            no data
          </Typography>
        )}
      </TableCell>
      <TableCell sx={{ border: 0 }} align="right">
        <Tooltip
          title={point?.progress != null ? `${point.progress.toFixed(0)}% of the way from baseline to target` : ""}
        >
          <Typography variant="caption" color="text.secondary">
            {point?.target != null ? `target ${formatNumber(point.target, trend.unit)}` : "no target"}
          </Typography>
        </Tooltip>
      </TableCell>
      <TableCell sx={{ border: 0 }}>
        <StatusChip status={KPI_STATUS_LABELS[point?.status ?? "NO_TARGET"]} />
      </TableCell>
      <TableCell sx={{ border: 0 }} align="right">
        <Sparkline data={series(trend)} color={lineColor} />
      </TableCell>
    </TableRow>
  );
}

/** The trend to feature: the selected one, else the first. */
export function selectedTrend(trends: KpiTrend[], selectedId: string | null): KpiTrend | undefined {
  return trends.find((t) => t.kpiId === selectedId) ?? trends[0];
}

/**
 * KPI performance, shared by the institution, program and project dashboards: the KPI table
 * (value, target, status and sparkline for each KPI's latest year with data), then the selected KPI's trend chart and
 * its breakdown by disaggregate. Selecting a row features that KPI in the chart and breakdown.
 */
export function KpiPerformance({
  title,
  caption,
  trends,
  loading = false,
  emptyText,
  filter,
  selectedId,
  onSelect,
  categoryOf,
  collapsedCategories,
}: {
  title: string;
  caption?: string;
  trends: KpiTrend[];
  loading?: boolean;
  emptyText: string;
  /** the filter the trends were read with; the breakdown uses the same */
  filter: OutcomeFilter;
  selectedId: string | null;
  onSelect: (kpiId: string) => void;
  /** groups the rows under category headings, in order of first appearance */
  categoryOf?: (trend: KpiTrend) => string;
  /** with categories: how many to show before "Show all" */
  collapsedCategories?: number;
}) {
  const theme = useTheme();
  const [showAll, setShowAll] = React.useState(false);
  const selected = selectedTrend(trends, selectedId);
  const selectedPoint = headline(selected);

  const groups: { category: string | null; trends: KpiTrend[] }[] = React.useMemo(() => {
    if (!categoryOf) return [{ category: null, trends }];
    const byCategory = new Map<string, KpiTrend[]>();
    for (const t of trends) byCategory.set(categoryOf(t), [...(byCategory.get(categoryOf(t)) ?? []), t]);
    return [...byCategory.entries()].map(([category, list]) => ({ category, trends: list }));
  }, [trends, categoryOf]);
  const collapsed = !showAll && collapsedCategories != null && groups.length > collapsedCategories;
  const visibleGroups = collapsed ? groups.slice(0, collapsedCategories) : groups;

  return (
    <Stack spacing={3}>
      <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
        <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            {title}
          </Typography>
          {caption && (
            <Typography variant="caption" color="text.secondary">
              {caption}
            </Typography>
          )}
        </Stack>
        {loading ? (
          <Stack spacing={1}>
            {Array.from({ length: 5 }, (_, i) => (
              <Skeleton key={i} height={36} />
            ))}
          </Stack>
        ) : trends.length === 0 ? (
          <Typography variant="body2" color="text.secondary" sx={{ py: 2 }}>
            {emptyText}
          </Typography>
        ) : (
          <Table size="small">
            <TableBody>
              {visibleGroups.map((group) => (
                <React.Fragment key={group.category ?? ""}>
                  {group.category != null && (
                    <TableRow>
                      <TableCell colSpan={6} sx={{ border: 0, pt: 2, pb: 0.5 }}>
                        <Typography variant="subtitle2" sx={{ fontWeight: 700 }} color="primary.main">
                          {group.category}
                        </Typography>
                      </TableCell>
                    </TableRow>
                  )}
                  {group.trends.map((trend) => (
                    <KpiTableRow
                      key={trend.kpiId}
                      trend={trend}
                      selected={trend.kpiId === selected?.kpiId}
                      onSelect={() => onSelect(trend.kpiId)}
                      lineColor={theme.palette.statusOnTrack.dark}
                    />
                  ))}
                </React.Fragment>
              ))}
            </TableBody>
          </Table>
        )}
        {collapsed && !loading && (
          <Typography
            variant="body2"
            color="primary.main"
            sx={{ mt: 1, cursor: "pointer", fontWeight: 600 }}
            onClick={() => setShowAll(true)}
          >
            Show all {trends.length} KPIs ↓
          </Typography>
        )}
      </Card>

      {selected && (
        <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
          <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              {selected.kpiCode} — {selected.kpiName}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              yearly {selected.unit ?? "values"} · dashed line = target
            </Typography>
          </Stack>
          {series(selected).length >= 2 ? (
            <KpiTrendChart
              data={series(selected)}
              target={selectedPoint?.target ?? undefined}
              isPercent={isPercentUnit(selected.unit)}
            />
          ) : (
            <Typography variant="body2" color="text.secondary" sx={{ py: 3 }}>
              Not enough years of data to draw a trend yet.
            </Typography>
          )}
          <Typography variant="caption" color="text.disabled" sx={{ mt: 1, display: "block" }}>
            Select any KPI row above to feature its trend here.
          </Typography>
        </Card>
      )}

      {selected && selectedPoint && (
        <KpiBreakdown key={selected.kpiId} kpi={selected} filter={filter} year={selectedPoint.year} />
      )}
    </Stack>
  );
}
