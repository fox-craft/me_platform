import { notFound } from "next/navigation";
import { Card, Chip, Grid, LinearProgress, Link, Stack, Typography } from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { PROGRAMS, PROJECTS } from "@/lib/mocks/fixtures";

export default async function ProgramDetailPage(
  { params }:
    { params: Promise<{ programId: string }>; }
) {
  const { programId } = await params;
  const program = PROGRAMS.find((p) => p.id === programId);
  if (!program) notFound();

  const projects = PROJECTS.filter((p) => p.programId === program.id);

  return (
    <>
      <PageHeader title={program.name} description={`${program.region} · Led by ${program.lead}`} action={<StatusChip status={program.status} />} />

      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        <Grid size={{ xs: 12, md: 6 }}>
          <Card sx={{ p: 2.5 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
              Overall progress
            </Typography>
            <LinearProgress variant="determinate" value={program.progress} sx={{ height: 8, borderRadius: 4, mb: 1 }} />
            <Typography variant="h5" className="tabular-nums" sx={{ fontWeight: 700 }}>
              {program.progress}%
            </Typography>
          </Card>
        </Grid>
        <Grid size={{ xs: 12, md: 6 }}>
          <Card sx={{ p: 2.5 }}>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
              Budget utilization
            </Typography>
            <LinearProgress variant="determinate" value={program.budgetUtilization} color="secondary" sx={{ height: 8, borderRadius: 4, mb: 1 }} />
            <Typography variant="h5" sx={{ fontWeight: 700 }} className="tabular-nums">
              {program.budgetUtilization}%
            </Typography>
          </Card>
        </Grid>
      </Grid>

      <Card sx={{ p: 2.5 }}>
        <Typography variant="subtitle1" sx={{ fontWeight: 700, mb: 2 }}>
          Projects under this program
        </Typography>
        <Stack spacing={1.5}>
          {projects.map((project) => (
            <Stack
              key={project.id}
              direction="row"

              sx={{
                py: 1.25, borderBottom: "1px solid", borderColor: "divider", "&:last-of-type": { borderBottom: "none" },
                justifyContent: "space-between",
                alignItems: "center"
              }}
            >
              <Stack>
                <Link
                  href={`/projects/${project.id}`}
                  sx={{ textDecoration: "none", fontWeight: 700, fontSize: "0.875rem", "&:hover": { textDecoration: "underline" } }}
                >
                  {project.name}
                </Link>
                <Typography variant="caption" color="text.secondary">
                  {project.country}
                </Typography>
              </Stack>
              <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
                <Chip label={`${project.progress}%`} size="small" variant="outlined" />
                <StatusChip status={project.status} />
              </Stack>
            </Stack>
          ))}
          {projects.length === 0 && (
            <Typography variant="body2" color="text.secondary">
              No projects recorded for this program yet.
            </Typography>
          )}
        </Stack>
      </Card>
    </>
  );
}
