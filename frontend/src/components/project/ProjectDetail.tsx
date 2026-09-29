"use client"
import NextLink from "next/link";
import { Card, Grid, LinearProgress, Link, Stack, Typography } from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { PROGRAMS } from "@/lib/mocks/fixtures";
import { ProjectSummary } from "@/types";

export default function ProjectDetail(
    { project }: { project: ProjectSummary }
) {
    const program = PROGRAMS.find((p) => p.id === project.programId);

    return (
        <>
            <PageHeader
                title={project.name}
                description={
                    <>
                        {project.country}
                        {program && (
                            <>
                                {" · "}
                                <Link component={NextLink} href={`/programs/${program.id}`} underline="hover">
                                    {program.name}
                                </Link>
                            </>
                        )}
                    </>
                }
                action={<StatusChip status={project.status} />}
            />

            <Grid container spacing={2.5}>
                <Grid size={{ xs: 12, md: 6 }}>
                    <Card sx={{ p: 2.5 }}>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                            Progress
                        </Typography>
                        <LinearProgress variant="determinate" value={project.progress} sx={{ height: 8, borderRadius: 4, mb: 1 }} />
                        <Typography variant="h5" sx={{ fontWeight: 700 }} className="tabular-nums">
                            {project.progress}%
                        </Typography>
                    </Card>
                </Grid>
                <Grid size={{ xs: 12, md: 6 }}>
                    <Card sx={{ p: 2.5 }}>
                        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                            Timeline
                        </Typography>
                        <Stack direction="row" spacing={1}>
                            <Typography variant="body1" sx={{ fontWeight: 600 }}>
                                {project.startDate}
                            </Typography>
                            <Typography variant="body1" color="text.secondary">
                                →
                            </Typography>
                            <Typography variant="body1" sx={{ fontWeight: 600 }}>
                                {project.endDate}
                            </Typography>
                        </Stack>
                    </Card>
                </Grid>
            </Grid>
        </>
    );
}
