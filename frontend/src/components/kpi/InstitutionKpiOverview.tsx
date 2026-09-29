"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Alert,
  Box,
  Card,
  CardActionArea,
  Grid,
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
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { PageHeader } from "@/components/common/PageHeader";
import { Sparkline } from "./Sparkline";
import { YearSelect } from "./YearSelect";
import { byKpiId, formatNumber, headline, isPercentUnit, series as seriesOf, yearsWithData } from "./kpi-format";
import { useKpiOptions, useProjectOptions } from "@/lib/framework/queries";
import { useKpiTrends, useProgramSummaries } from "@/lib/dashboard/queries";
import type { Kpi } from "@/types/framework";
import { KPI_STATUS_LABELS, type KpiStatus, type TrendPoint } from "@/types/dashboard";

/** A KPI row: the registry entry, its headline point for the selected year and its yearly series. */
interface KpiRow {
  kpi: Kpi;
  point: TrendPoint | null;
  series: { year: number; value: number }[];
}

interface KpiCategory {
  category: string;
  kpis: KpiRow[];
}

function Dot({ color }: { color: string }) {
  return (
    <Box component="span" sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: color, display: "inline-block" }} />
  );
}

const STATUS_STRIP: { status: KpiStatus; color: string; label: string }[] = [
  { status: "ON_TRACK", color: "statusOnTrack.main", label: "KPIs on track" },
  { status: "AT_RISK", color: "statusAtRisk.main", label: "at risk (80–99% of target)" },
  { status: "OFF_TRACK", color: "statusDelayed.main", label: "off track" },
  { status: "NO_TARGET", color: "text.disabled", label: "without data or target" },
];

/** Screen 1 — Institution overview: status strip, KPI registry by category, program drill-down cards. */
export function InstitutionKpiOverview() {
  const theme = useTheme();
  const [showAll, setShowAll] = React.useState(false);
  const [year, setYear] = React.useState<number | null>(null);

  // the KPI registry, in code order, and every KPI's yearly trend in one request
  const kpis = useKpiOptions<Kpi[]>({ select: (all) => all });
  const kpiIds = React.useMemo(() => (kpis.data ?? []).map((k) => k.id), [kpis.data]);
  const trends = useKpiTrends(kpiIds, {}, "YEARS", { select: byKpiId });
  const programs = useProgramSummaries(year ?? undefined);
  const projectCount = useProjectOptions({ select: (all) => all.length });

  const years = React.useMemo(() => yearsWithData(trends.data?.values()), [trends.data]);
  const dataThrough = years[0];

  const categories: KpiCategory[] = React.useMemo(() => {
    const groups = new Map<string, KpiRow[]>();
    for (const kpi of kpis.data ?? []) {
      const trend = trends.data?.get(kpi.id);
      const row: KpiRow = {
        kpi,
        point: headline(trend, year),
        series: seriesOf(trend),
      };
      const category = kpi.category?.trim() || "Other";
      groups.set(category, [...(groups.get(category) ?? []), row]);
    }
    return [...groups.entries()].map(([category, rows]) => ({ category, kpis: rows }));
  }, [kpis.data, trends.data, year]);

  const statusCounts = React.useMemo(() => {
    const counts: Record<KpiStatus, number> = { ON_TRACK: 0, AT_RISK: 0, OFF_TRACK: 0, NO_TARGET: 0 };
    categories.forEach((c) => c.kpis.forEach((r) => (counts[r.point?.status ?? "NO_TARGET"] += 1)));
    return counts;
  }, [categories]);

  const totalKpis = kpis.data?.length ?? 0;
  const visibleCategories = showAll ? categories : categories.slice(0, 2);
  const loadingRows = kpis.isLoading || (kpiIds.length > 0 && trends.isLoading);
  const error = kpis.error ?? trends.error;

  return (
    <Stack spacing={3}>
      {/* Header */}
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <PageHeader
          title="Institutional KPIs"
          description="Top-level indicators IITA reports against its institutional strategy."
        />
        <Stack direction="row" spacing={2} sx={{ alignItems: "center", mb: 3 }}>
          <Typography variant="body2" color="text.secondary">
            {programs.data?.length ?? "…"} programs · {projectCount.data ?? "…"} projects · {totalKpis} KPIs
            {dataThrough ? ` · data through ${dataThrough}` : ""}
          </Typography>
          <YearSelect years={years} value={year} onChange={setYear} />
        </Stack>
      </Stack>

      {error && <Alert severity="error">Could not load the KPIs: {error.message}</Alert>}

      {/* Status strip */}
      <Grid container spacing={2}>
        {STATUS_STRIP.map((s) => (
          <Grid key={s.status} size={{ xs: 12, sm: 6, md: 3 }}>
            <Card sx={{ p: 2, height: "100%" }}>
              <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                <Dot color={s.color} />
                <Typography variant="h6" sx={{ fontWeight: 700 }} className="tabular-nums">
                  {loadingRows ? <Skeleton width={24} /> : statusCounts[s.status]}
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  {s.label}
                </Typography>
              </Stack>
            </Card>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={3}>
        {/* KPIs by category */}
        <Grid size={{ xs: 12, md: 8 }}>
          <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
            <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                KPIs by category
              </Typography>
              <Typography variant="caption" color="text.secondary">
                institution level · {year ?? "latest year with data"}
              </Typography>
            </Stack>

            {loadingRows ? (
              <Stack spacing={1} sx={{ py: 1 }}>
                {Array.from({ length: 6 }, (_, i) => (
                  <Skeleton key={i} height={36} />
                ))}
              </Stack>
            ) : (
              <Table size="small">
                <TableBody>
                  {visibleCategories.map((group) => (
                    <React.Fragment key={group.category}>
                      <TableRow>
                        <TableCell colSpan={5} sx={{ border: 0, pt: 2, pb: 0.5 }}>
                          <Typography variant="subtitle2" sx={{ fontWeight: 700 }} color="primary.main">
                            {group.category}
                          </Typography>
                        </TableCell>
                      </TableRow>
                      {group.kpis.map(({ kpi, point, series }) => (
                        <TableRow key={kpi.id} hover>
                          <TableCell sx={{ border: 0, width: "38%" }}>
                            <Typography variant="body2">{kpi.name}</Typography>
                            <Typography variant="caption" color="text.secondary">
                              {kpi.code}
                              {point && year == null ? ` · ${point.year}` : ""}
                            </Typography>
                          </TableCell>
                          <TableCell sx={{ border: 0 }} align="right">
                            {point?.value != null ? (
                              <>
                                <Typography
                                  variant="body2"
                                  sx={{ fontWeight: 700 }}
                                  className="tabular-nums"
                                  component="span"
                                >
                                  {formatNumber(point.value, kpi.unit)}
                                </Typography>{" "}
                                <Typography variant="caption" color="text.secondary">
                                  {isPercentUnit(kpi.unit) ? "" : (kpi.unit ?? "")}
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
                              title={
                                point?.progress != null
                                  ? `${point.progress.toFixed(0)}% of the way from baseline to target`
                                  : ""
                              }
                            >
                              <Typography variant="caption" color="text.secondary">
                                {point?.target != null ? `target ${formatNumber(point.target, kpi.unit)}` : "no target"}
                              </Typography>
                            </Tooltip>
                          </TableCell>
                          <TableCell sx={{ border: 0 }}>
                            <StatusChip status={KPI_STATUS_LABELS[point?.status ?? "NO_TARGET"]} />
                          </TableCell>
                          <TableCell sx={{ border: 0 }} align="right">
                            <Sparkline data={series} color={theme.palette.statusOnTrack.dark} />
                          </TableCell>
                        </TableRow>
                      ))}
                    </React.Fragment>
                  ))}
                  {categories.length === 0 && (
                    <TableRow>
                      <TableCell sx={{ border: 0 }}>
                        <Typography variant="body2" color="text.secondary">
                          No KPIs defined yet.
                        </Typography>
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            )}

            {!showAll && categories.length > 2 && (
              <Typography
                variant="body2"
                color="primary.main"
                sx={{ mt: 1, cursor: "pointer", fontWeight: 600 }}
                onClick={() => setShowAll(true)}
              >
                Show all {totalKpis} KPIs ↓
              </Typography>
            )}
          </Card>
        </Grid>

        {/* Programs — drill-down entry point */}
        <Grid size={{ xs: 12, md: 4 }}>
          <Stack spacing={1.5}>
            <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center" }}>
              <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                Programs
              </Typography>
              <Typography variant="caption" color="text.secondary">
                select to drill down
              </Typography>
            </Stack>

            {programs.error && <Alert severity="error">Could not load the programs: {programs.error.message}</Alert>}
            {programs.isLoading &&
              Array.from({ length: 4 }, (_, i) => <Skeleton key={i} variant="rounded" height={88} />)}

            {(programs.data ?? []).map((program) => (
              <Card key={program.programId} variant="outlined">
                <CardActionArea
                  component={NextLink}
                  href={`/dashboard/program-kpis/${program.programId}`}
                  sx={{ p: 2 }}
                >
                  <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                    <Stack spacing={0.5} sx={{ minWidth: 0 }}>
                      <Typography variant="body2" sx={{ fontWeight: 700 }} noWrap>
                        {program.name}{" "}
                        <Typography component="span" variant="caption" color="text.secondary">
                          ({program.code})
                        </Typography>
                      </Typography>
                      <Typography variant="caption" color="text.secondary">
                        {program.projects} projects · {program.kpis} KPIs
                        {program.firstYear
                          ? ` · ${program.firstYear === program.lastYear ? program.firstYear : `${program.firstYear}–${program.lastYear}`}`
                          : " · no data yet"}
                      </Typography>
                      <Stack direction="row" spacing={1} sx={{ pt: 0.5, alignItems: "center" }}>
                        {(
                          [
                            ["statusOnTrack.main", program.onTrack, "on track"],
                            ["statusAtRisk.main", program.atRisk, "at risk"],
                            ["statusDelayed.main", program.offTrack, "off track"],
                          ] as const
                        ).map(([color, count, label]) => (
                          <Tooltip key={label} title={`${count} KPIs ${label}`}>
                            <Stack direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
                              <Dot color={color} />
                              <Typography variant="caption" className="tabular-nums">
                                {count}
                              </Typography>
                            </Stack>
                          </Tooltip>
                        ))}
                      </Stack>
                    </Stack>
                    <ChevronRightRoundedIcon fontSize="small" color="action" />
                  </Stack>
                </CardActionArea>
              </Card>
            ))}
            {programs.data?.length === 0 && (
              <Typography variant="body2" color="text.secondary">
                No programs to show.
              </Typography>
            )}

            <Box
              sx={{
                p: 2,
                borderRadius: 2,
                bgcolor: "statusOnTrack.light",
                border: "1px solid",
                borderColor: "divider",
              }}
            >
              <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
                Institution figures are computed at institution level from the outcome data — never by adding the
                program cards on this screen.
              </Typography>
            </Box>
          </Stack>
        </Grid>
      </Grid>
    </Stack>
  );
}
