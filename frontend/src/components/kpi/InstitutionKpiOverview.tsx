"use client";

import * as React from "react";
import NextLink from "next/link";
import {
    Box,
    Card,
    CardActionArea,
    Grid,
    Stack,
    Table,
    TableBody,
    TableCell,
    TableRow,
    Typography,
    useTheme,
} from "@mui/material";
import SyncRoundedIcon from "@mui/icons-material/SyncRounded";
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import { StatusChip } from "@/components/common/StatusChip";
import {
    getInstitutionOverview,
    STATUS_LABEL,
    type KpiRow,
    type ProgramCard,
} from "@/lib/mocks/kpi-fixtures";
import { Sparkline } from "./Sparkline";
import { PageHeader } from "../common/PageHeader";

function formatValue(kpi: KpiRow): string {
    if (kpi.isPercent) return `${kpi.value}%`;
    return kpi.value.toLocaleString(undefined, { maximumFractionDigits: kpi.unit === "ratio" ? 1 : 0 });
}

function useStatusHex() {
    const theme = useTheme();
    // The mockups render every trend sparkline in the same neutral teal/green
    // regardless of the KPI's status — status is conveyed by the chip, not the line.
    return () => theme.palette.statusOnTrack.dark;
}

function Dot({ color }: { color: string }) {
    return <Box component="span" sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: color, display: "inline-block" }} />;
}

type KpiCategory = {
    category: string;
    kpis: KpiRow[];
};

/** Screen 1 — Institution overview: status strip, KPI registry by category, program drill-down cards. */
export function InstitutionKpiOverview() {
    const data = React.useMemo(() => getInstitutionOverview(), []);
    const [showAll, setShowAll] = React.useState(false);
    const statusHex = useStatusHex();

    const visibleCategories: KpiCategory[] = showAll ? data.categories : data.categories.slice(0, 2);
    const totalKpis = data.categories.reduce(
        (total: number, category: KpiCategory) => total + category.kpis.length,
        0,
    );

    return (
        <Stack spacing={3}>
            {/* Header */}
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ justifyContent: "space-between", alignItems: { sm: "flex-end" } }}>
                <PageHeader
                    title="Institutional KPIs"
                    description="Top-level indicators IITA reports against its institutional strategy."
                />
                <Typography variant="body2" color="text.secondary">
                    {data.programsCount} programs · {data.projectsCount} projects · {totalKpis} KPIs · data through {data.dataThrough}
                </Typography>
            </Stack>

            {/* Status strip */}
            <Grid container spacing={2}>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                    <Card sx={{ p: 2, height: "100%" }}>
                        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                            <Dot color="statusOnTrack.main" />
                            <Typography variant="h6" sx={{ fontWeight: 700 }} className="tabular-nums">
                                {data.statusCounts.onTrack}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                                KPIs on track
                            </Typography>
                        </Stack>
                    </Card>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                    <Card sx={{ p: 2, height: "100%" }}>
                        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                            <Dot color="statusAtRisk.main" />
                            <Typography variant="h6" sx={{ fontWeight: 700 }} className="tabular-nums">
                                {data.statusCounts.atRisk}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                                at risk (80–99% of target)
                            </Typography>
                        </Stack>
                    </Card>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                    <Card sx={{ p: 2, height: "100%" }}>
                        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                            <Dot color="statusDelayed.main" />
                            <Typography variant="h6" sx={{ fontWeight: 700 }} className="tabular-nums">
                                {data.statusCounts.offTrack}
                            </Typography>
                            <Typography variant="body2" color="text.secondary">
                                off track
                            </Typography>
                        </Stack>
                    </Card>
                </Grid>
                <Grid size={{ xs: 12, sm: 6, md: 3 }}>
                    <Card sx={{ p: 2, height: "100%" }}>
                        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
                            <SyncRoundedIcon fontSize="small" color="action" />
                            <Typography variant="body2" color="text.secondary">
                                synced {data.lastSynced} · reconciled ✓
                            </Typography>
                        </Stack>
                    </Card>
                </Grid>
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
                                institution level · ordered by registry sort order
                            </Typography>
                        </Stack>

                        <Table size="small">
                            <TableBody>
                                {visibleCategories.map((group: KpiCategory) => (
                                    <React.Fragment key={group.category}>
                                        <TableRow>
                                            <TableCell colSpan={5} sx={{ border: 0, pt: 2, pb: 0.5 }}>
                                                <Typography variant="subtitle2" sx={{ fontWeight: 700 }} color="primary.main">
                                                    {group.category}
                                                </Typography>
                                            </TableCell>
                                        </TableRow>
                                        {group.kpis.map((kpi: KpiRow) => (
                                            <TableRow key={kpi.code} hover>
                                                <TableCell sx={{ border: 0, width: "38%" }}>
                                                    <Typography variant="body2">{kpi.label}</Typography>
                                                </TableCell>
                                                <TableCell sx={{ border: 0 }} align="right">
                                                    <Typography variant="body2" sx={{ fontWeight: 700 }} className="tabular-nums">
                                                        {formatValue(kpi)}
                                                    </Typography>
                                                    {" "}
                                                    <Typography variant="caption" color="text.secondary">
                                                        {kpi.unit !== "ratio" && !kpi.isPercent ? kpi.unit : ""}
                                                    </Typography>
                                                    {kpi.countOf && (
                                                        <Typography variant="caption" sx={{ color: "text.secondary", display: "block" }}>
                                                            {kpi.countOf.numerator.toLocaleString()} of {kpi.countOf.denominator.toLocaleString()}
                                                        </Typography>
                                                    )}
                                                </TableCell>
                                                <TableCell sx={{ border: 0 }} align="right">
                                                    <Typography variant="caption" color="text.secondary">
                                                        {kpi.target ? `target ${kpi.isPercent ? `${kpi.target}%` : kpi.target.toLocaleString()}` : "no target"}
                                                    </Typography>
                                                </TableCell>
                                                <TableCell sx={{ border: 0 }}>
                                                    <StatusChip status={STATUS_LABEL[kpi.status]} />
                                                </TableCell>
                                                <TableCell sx={{ border: 0 }} align="right">
                                                    <Sparkline data={kpi.trend} color={statusHex()} />
                                                </TableCell>
                                            </TableRow>
                                        ))}
                                    </React.Fragment>
                                ))}
                            </TableBody>
                        </Table>

                        {!showAll && data.categories.length > 2 && (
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

                        {data.programs.map((program: ProgramCard) => (
                            <Card key={program.id} variant="outlined">
                                <CardActionArea component={NextLink} href={`/dashboard/program-kpis/${program.id}`} sx={{ p: 2 }}>
                                    <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                                        <Stack spacing={0.5} sx={{ minWidth: 0 }}>
                                            <Typography variant="body2" sx={{ fontWeight: 700 }} noWrap>
                                                {program.name}{" "}
                                                <Typography component="span" variant="caption" color="text.secondary">
                                                    ({program.code})
                                                </Typography>
                                            </Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                {program.projectsCount} projects · {program.peopleReached.toLocaleString()} people reached {program.yearsLabel}
                                            </Typography>
                                            <Stack direction="row" spacing={1} sx={{ pt: 0.5, alignItems: "center" }}>
                                                <Stack direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
                                                    <Dot color="statusOnTrack.main" />
                                                    <Typography variant="caption" className="tabular-nums">{program.statusCounts.onTrack}</Typography>
                                                </Stack>
                                                <Stack direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
                                                    <Dot color="statusAtRisk.main" />
                                                    <Typography variant="caption" className="tabular-nums">{program.statusCounts.atRisk}</Typography>
                                                </Stack>
                                                <Stack direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
                                                    <Dot color="statusDelayed.main" />
                                                    <Typography variant="caption" className="tabular-nums">{program.statusCounts.offTrack}</Typography>
                                                </Stack>
                                            </Stack>
                                        </Stack>
                                        <ChevronRightRoundedIcon fontSize="small" color="action" />
                                    </Stack>
                                </CardActionArea>
                            </Card>
                        ))}

                        <Box sx={{ p: 2, borderRadius: 2, bgcolor: "statusOnTrack.light", border: "1px solid", borderColor: "divider" }}>
                            <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
                                Institution figures are computed at institution level from the row data — never by adding the program
                                cards on this screen.
                            </Typography>
                        </Box>
                    </Stack>
                </Grid>
            </Grid>
        </Stack>
    );
}