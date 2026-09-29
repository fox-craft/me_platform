"use client";

import * as React from "react";
import NextLink from "next/link";
import {
    Box,
    Card,
    CardActionArea,
    Grid,
    Link,
    Stack,
    Table,
    TableBody,
    TableCell,
    TableRow,
    Typography,
    useTheme,
} from "@mui/material";
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { Sparkline } from "./Sparkline";
import { KpiTrendChart } from "./KpiTrendChart";
import { STATUS_LABEL, type KpiRow, type ProgramView } from "@/lib/mocks/kpi-fixtures";

function formatValue(kpi: KpiRow): string {
    if (kpi.isPercent) return `${kpi.value}%`;
    return kpi.value.toLocaleString(undefined, { maximumFractionDigits: kpi.unit === "ratio" ? 1 : 0 });
}

function KpiTableRow({
    kpi,
    selected,
    onSelect,
    lineColor,
}: {
    kpi: KpiRow;
    selected: boolean;
    onSelect: () => void;
    lineColor: string;
}) {
    return (
        <TableRow hover selected={selected} onClick={onSelect} sx={{ cursor: "pointer" }}>
            <TableCell sx={{ border: 0 }}>
                <Typography variant="caption" color="text.disabled">
                    {kpi.code}
                </Typography>
            </TableCell>
            <TableCell sx={{ border: 0 }}>
                <Typography variant="body2">{kpi.label}</Typography>
            </TableCell>
            <TableCell sx={{ border: 0 }} align="right">
                <Typography variant="body2" sx={{ fontWeight: 700 }} className="tabular-nums">
                    {formatValue(kpi)}
                </Typography>
                {kpi.countOf && (
                    <Typography variant="caption" color="text.secondary" sx={{ display: "block" }}>
                        {kpi.countOf.numerator.toLocaleString()} of {kpi.countOf.denominator.toLocaleString()}
                    </Typography>
                )}
            </TableCell>
            <TableCell sx={{ border: 0 }} align="right">
                <Typography variant="caption" color="text.secondary">
                    {kpi.target ? (kpi.isPercent ? `${kpi.target}%` : kpi.target.toLocaleString()) : "no target"}
                </Typography>
            </TableCell>
            <TableCell sx={{ border: 0 }}>
                <StatusChip status={STATUS_LABEL[kpi.status]} />
            </TableCell>
            <TableCell sx={{ border: 0 }} align="right">
                <Sparkline data={kpi.trend} color={lineColor} />
            </TableCell>
        </TableRow>
    );
}

/** Screen 2 — Program view: program-level KPI table, featured trend chart, project drill-down cards. */
export function ProgramKpiView({ program }: { program: ProgramView }) {
    const theme = useTheme();
    const [showAdmin, setShowAdmin] = React.useState(false);
    const [selectedCode, setSelectedCode] = React.useState(program.surveyKpis[0]?.code);

    const selectedKpi = [...program.surveyKpis, ...program.adminKpis].find((k) => k.code === selectedCode) ?? program.surveyKpis[0];

    return (
        <Stack spacing={3}>
            <Stack direction={{ xs: "column", sm: "row" }} spacing={1} sx={{ justifyContent: "space-between", alignItems: { sm: "flex-end" } }}>
                <Stack spacing={0.25}>
                    <Typography variant="caption" color="text.secondary">
                        <Link component={NextLink} href="/dashboard" underline="hover" color="inherit">
                            Institution
                        </Link>{" "}
                        / {program.name} ({program.code})
                    </Typography>
                    <Typography variant="h5" sx={{ fontWeight: 700 }}>
                        {program.name}
                    </Typography>
                </Stack>
                <Typography variant="body2" color="text.secondary">
                    {program.projects.length} projects · {program.yearsLabel} · {program.peopleReached.toLocaleString()} people reached
                </Typography>
            </Stack>

            <Grid container spacing={3}>
                <Grid size={{ xs: 12, md: 8 }}>
                    <Stack spacing={3}>
                        <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                            <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                                    Program KPIs — {program.yearsLabel.split(/[–-]/).pop()}
                                </Typography>
                                <Typography variant="caption" color="text.secondary">
                                    computed at program level, deduplicated across projects
                                </Typography>
                            </Stack>

                            <Table size="small">
                                <TableBody>
                                    {program.surveyKpis.map((kpi) => (
                                        <KpiTableRow
                                            key={kpi.code}
                                            kpi={kpi}
                                            selected={kpi.code === selectedKpi?.code}
                                            onSelect={() => setSelectedCode(kpi.code)}
                                            lineColor={theme.palette.statusOnTrack.dark}
                                        />
                                    ))}
                                </TableBody>
                            </Table>

                            {!showAdmin ? (
                                <Typography
                                    variant="body2"
                                    color="primary.main"
                                    sx={{ mt: 1, cursor: "pointer", fontWeight: 600 }}
                                    onClick={() => setShowAdmin(true)}
                                >
                                    Show admin-sourced KPIs ({program.adminKpis.length}) ↓
                                </Typography>
                            ) : (
                                <Table size="small">
                                    <TableBody>
                                        {program.adminKpis.map((kpi) => (
                                            <KpiTableRow
                                                key={kpi.code}
                                                kpi={kpi}
                                                selected={kpi.code === selectedKpi?.code}
                                                onSelect={() => setSelectedCode(kpi.code)}
                                                lineColor={theme.palette.statusOnTrack.dark}
                                            />
                                        ))}
                                    </TableBody>
                                </Table>
                            )}
                        </Card>

                        {selectedKpi && (
                            <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                                <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                                    <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                                        {selectedKpi.code} — {selectedKpi.label}
                                    </Typography>
                                    <Typography variant="caption" color="text.secondary">
                                        yearly {selectedKpi.isPercent ? "rate" : "distinct people"} · dashed line = target
                                    </Typography>
                                </Stack>
                                <KpiTrendChart data={selectedKpi.trend} target={selectedKpi.target} isPercent={selectedKpi.isPercent} />
                                <Typography variant="caption" color="text.disabled" sx={{ mt: 1, display: "block" }}>
                                    Select any KPI row above to feature its trend here.
                                </Typography>
                            </Card>
                        )}
                    </Stack>
                </Grid>

                <Grid size={{ xs: 12, md: 4 }}>
                    <Stack spacing={1.5}>
                        <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "center" }}>
                            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                                Projects
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                                select to drill down
                            </Typography>
                        </Stack>

                        {program.projects.map((project) => (
                            <Card key={project.id} variant="outlined">
                                <CardActionArea component={NextLink} href={`/dashboard/program-kpis/${program.id}/${project.id}`} sx={{ p: 2 }}>
                                    <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                                        <Stack spacing={0.5} sx={{ minWidth: 0 }}>
                                            <Typography variant="body2" sx={{ fontWeight: 700 }} noWrap>
                                                {project.code} · {project.name}
                                            </Typography>
                                            <Typography variant="caption" color="text.secondary">
                                                {project.yearsLabel} · {project.peopleReached.toLocaleString()} people
                                            </Typography>
                                        </Stack>
                                        <Stack direction="row" spacing={1} sx={{ flexShrink: 0, alignItems: "center" }}>
                                            <StatusChip status={STATUS_LABEL[project.status]} />
                                            <ChevronRightRoundedIcon fontSize="small" color="action" />
                                        </Stack>
                                    </Stack>
                                </CardActionArea>
                            </Card>
                        ))}

                        <Box sx={{ p: 2, borderRadius: 2, bgcolor: "statusOnTrack.light", border: "1px solid", borderColor: "divider" }}>
                            <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
                                Program totals are deduplicated across projects: people in two {program.code} projects count once. The
                                project cards do not sum to the program figure — by design.
                            </Typography>
                        </Box>
                    </Stack>
                </Grid>
            </Grid>
        </Stack>
    );
}