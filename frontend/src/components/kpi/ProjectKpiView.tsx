"use client";

import NextLink from "next/link";
import {
    Box,
    Card,
    Grid,
    Link,
    Stack,
    Table,
    TableBody,
    TableCell,
    TableContainer,
    TableHead,
    TableRow,
    Typography,
} from "@mui/material";
import InfoOutlinedIcon from "@mui/icons-material/InfoOutlined";
import ArrowForwardRoundedIcon from "@mui/icons-material/ArrowForwardRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { STATUS_LABEL, type KpiRow, type ProjectView } from "@/lib/mocks/kpi-fixtures";

function formatValue(kpi: KpiRow): string {
    if (kpi.isPercent) return `${kpi.value}%`;
    return kpi.value.toLocaleString();
}

function StatCard({ kpi }: { kpi: KpiRow }) {
    return (
        <Card sx={{ p: 2, height: "100%" }}>
            <Stack spacing={1}>
                <Stack direction="row" sx={{ justifyContent: "space-between", alignItems: "flex-start" }}>
                    <Typography variant="caption" color="text.secondary">
                        {kpi.code} · 2024
                    </Typography>
                    <StatusChip status={STATUS_LABEL[kpi.status]} />
                </Stack>
                <Typography variant="body2" color="text.secondary">
                    {kpi.label}
                </Typography>
                <Typography variant="h5" sx={{ fontWeight: 700 }} className="tabular-nums">
                    {formatValue(kpi)}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                    {kpi.countOf
                        ? `${kpi.countOf.numerator.toLocaleString()} of ${kpi.countOf.denominator.toLocaleString()} · target ${kpi.isPercent ? `${kpi.target}%` : kpi.target?.toLocaleString()
                        }`
                        : kpi.target
                            ? `distinct people · target ${kpi.target.toLocaleString()}`
                            : "distinct people · no target"}
                </Typography>
            </Stack>
        </Card>
    );
}

/** Screen 3 — Project view: latest-year stat cards, values-by-year table, sex split, provenance panel. */
export function ProjectKpiView({ project }: { project: ProjectView }) {
    const years = [2020, 2021, 2022, 2023, 2024];
    const totalSex = project.sexSplit.female + project.sexSplit.male;
    const femalePct = totalSex ? Math.round((project.sexSplit.female / totalSex) * 1000) / 10 : 0;
    const malePct = totalSex ? Math.round((project.sexSplit.male / totalSex) * 1000) / 10 : 0;

    return (
        <Stack spacing={3}>
            <Stack
                direction={{ xs: "column", sm: "row", }}
                spacing={1}
                sx={{ justifyContent: "space-between", alignItems: { sm: "flex-end" } }}
            >
                <Stack spacing={0.25}>
                    <Typography variant="caption" color="text.secondary">
                        <Link component={NextLink} href="/dashboard" underline="hover" color="inherit">
                            Institution
                        </Link>{" "}
                        /{" "}
                        <Link component={NextLink} href={`/dashboard/${project.programId}`} underline="hover" color="inherit">
                            {project.programName} ({project.programCode})
                        </Link>{" "}
                        / {project.code}
                    </Typography>
                    <Typography variant="h5" sx={{ fontWeight: 700 }}>
                        {project.code} · {project.name}
                    </Typography>
                </Stack>
                <Typography variant="body2" color="text.secondary">
                    {project.yearsLabel} · {project.peopleReached.toLocaleString()} people · {project.interviews.toLocaleString()} interviews ·{" "}
                    {project.formsCount} forms
                </Typography>
            </Stack>

            {/* Stat cards */}
            <Grid container spacing={2}>
                {project.statCards.map((kpi) => (
                    <Grid key={kpi.code} size={{ xs: 12, sm: 6, md: 3 }}>
                        <StatCard kpi={kpi} />
                    </Grid>
                ))}
            </Grid>

            <Grid container spacing={3}>
                <Grid size={{ xs: 12, md: 8 }}>
                    <Stack spacing={3}>
                        {/* Values by year */}
                        <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                            <Stack direction="row" sx={{ mb: 1, justifyContent: "space-between", alignItems: "baseline" }}>
                                <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
                                    KPI values by year
                                </Typography>
                                <Typography variant="caption" color="text.secondary">
                                    yearly figures are distinct people within that year — they do not sum to &ldquo;since {years[0]}&rdquo;
                                </Typography>
                            </Stack>

                            <TableContainer>
                                <Table size="small">
                                    <TableHead>
                                        <TableRow>
                                            <TableCell sx={{ border: 0 }}>Indicator</TableCell>
                                            {years.map((y) => (
                                                <TableCell key={y} sx={{ border: 0 }} align="right">
                                                    {y}
                                                </TableCell>
                                            ))}
                                            <TableCell sx={{ border: 0 }} align="right">
                                                Since {years[0]}
                                            </TableCell>
                                        </TableRow>
                                    </TableHead>
                                    <TableBody>
                                        {project.series.map((series) => (
                                            <TableRow key={series.code} hover>
                                                <TableCell sx={{ border: 0 }}>
                                                    <Typography variant="body2">
                                                        {series.code} · {series.label}
                                                    </Typography>
                                                </TableCell>
                                                {years.map((y) => {
                                                    const point = series.byYear.find((p) => p.year === y);
                                                    return (
                                                        <TableCell key={y} sx={{ border: 0 }} align="right" className="tabular-nums">
                                                            {point ? (series.isPercent ? `${point.value}%` : point.value.toLocaleString()) : "—"}
                                                        </TableCell>
                                                    );
                                                })}
                                                <TableCell sx={{ border: 0 }} align="right">
                                                    <Typography variant="body2" sx={{ fontWeight: 700 }} className="tabular-nums">
                                                        {series.sinceStart === null ? "—" : series.isPercent ? `${series.sinceStart}%` : series.sinceStart.toLocaleString()}
                                                    </Typography>
                                                </TableCell>
                                            </TableRow>
                                        ))}
                                    </TableBody>
                                </Table>
                            </TableContainer>
                        </Card>

                        {/* Sex split */}
                        <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
                            <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 700 }}>
                                2024 trained partners, by sex
                            </Typography>
                            <Stack spacing={1.5}>
                                <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
                                    <Typography variant="body2" sx={{ width: 64 }}>
                                        Female
                                    </Typography>
                                    <Box sx={{ flex: 1, height: 14, borderRadius: 1, bgcolor: "action.hover", overflow: "hidden" }}>
                                        <Box sx={{ width: `${femalePct}%`, height: "100%", bgcolor: "statusOnTrack.main" }} />
                                    </Box>
                                    <Typography variant="body2" className="tabular-nums" sx={{ width: 110, textAlign: "right", fontWeight: 700 }}>
                                        {project.sexSplit.female.toLocaleString()} · {femalePct}%
                                    </Typography>
                                </Stack>
                                <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
                                    <Typography variant="body2" sx={{ width: 64 }}>
                                        Male
                                    </Typography>
                                    <Box sx={{ flex: 1, height: 14, borderRadius: 1, bgcolor: "action.hover", overflow: "hidden" }}>
                                        <Box sx={{ width: `${malePct}%`, height: "100%", bgcolor: "statusOnTrack.light" }} />
                                    </Box>
                                    <Typography variant="body2" className="tabular-nums" sx={{ width: 110, textAlign: "right", fontWeight: 700 }}>
                                        {project.sexSplit.male.toLocaleString()} · {malePct}%
                                    </Typography>
                                </Stack>
                            </Stack>
                        </Card>
                    </Stack>
                </Grid>

                <Grid size={{ xs: 12, md: 4 }}>
                    <Stack spacing={2}>
                        <Card sx={{ p: 2.5 }}>
                            <Typography variant="subtitle1" sx={{ mb: 1.5, fontWeight: 700 }}>
                                Behind these numbers
                            </Typography>
                            <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase", fontWeight: 700 }}>
                                Source data
                            </Typography>
                            <Stack spacing={1} sx={{ mt: 1 }}>
                                {[
                                    ["Interview records", project.provenance.interviewRecords.toLocaleString()],
                                    ["Distinct people", project.provenance.distinctPeople.toLocaleString()],
                                    ["Forms feeding this project", project.provenance.formsFeedingProject.toLocaleString()],
                                    ["Consent refusals excluded", project.provenance.consentRefusalsExcluded.toLocaleString()],
                                    ["Last sync", project.provenance.lastSync],
                                ].map(([label, value]) => (
                                    <Stack key={label} direction="row" sx={{ justifyContent: "space-between" }}>
                                        <Typography variant="body2" color="text.secondary">
                                            {label}
                                        </Typography>
                                        <Typography variant="body2" sx={{ fontWeight: 600 }} className="tabular-nums">
                                            {value}
                                        </Typography>
                                    </Stack>
                                ))}
                            </Stack>
                            <Link
                                href="#"
                                underline="hover"
                                variant="body2"
                                sx={{ mt: 1.5, display: "inline-flex", alignItems: "center", gap: 0.5 }}
                            >
                                View source records <ArrowForwardRoundedIcon sx={{ fontSize: 14 }} />
                            </Link>
                        </Card>

                        <Card sx={{ p: 2.5 }}>
                            <Typography variant="caption" color="text.secondary" sx={{ textTransform: "uppercase", fontWeight: 700 }}>
                                KPI definition
                            </Typography>
                            <Typography variant="body2" sx={{ mt: 1 }}>
                                {project.definition.text}
                            </Typography>
                            {project.definition.isDemoProxy && (
                                <Stack
                                    direction="row"
                                    spacing={0.75}

                                    sx={{ mt: 1.5, p: 1, borderRadius: 1, bgcolor: "statusAtRisk.light", alignItems: "center" }}
                                >
                                    <InfoOutlinedIcon sx={{ fontSize: 16, color: "statusAtRisk.dark" }} />
                                    <Typography variant="caption" sx={{ color: "statusAtRisk.dark", fontWeight: 600 }}>
                                        Demo proxy definition — pending MELIA validation
                                    </Typography>
                                </Stack>
                            )}
                        </Card>

                        <Box sx={{ p: 2, borderRadius: 2, bgcolor: "statusOnTrack.light", border: "1px solid", borderColor: "divider" }}>
                            <Typography variant="caption" sx={{ color: "statusOnTrack.dark" }}>
                                &ldquo;Since {years[0]}&rdquo; counts each person once across the whole period — the yearly columns
                                deliberately do not add up to it.
                            </Typography>
                        </Box>
                    </Stack>
                </Grid>
            </Grid>
        </Stack>
    );
}