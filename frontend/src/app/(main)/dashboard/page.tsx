import { Grid, Card, Stack, Typography, Chip } from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { KpiCard } from "@/components/common/KpiCard";
import { StatusChip } from "@/components/common/StatusChip";
import { INSTITUTIONAL_KPIS, PROGRAMS } from "@/lib/mocks/fixtures";

export default function DashboardOverviewPage() {
  const spotlight = PROGRAMS.slice(0, 4);

  return (
    <>
      <PageHeader
        title="Overview"
        description="Institutional performance across IITA's active programs and projects."
      />

      <Grid container spacing={2.5} sx={{ mb: 3 }}>
        {INSTITUTIONAL_KPIS.map((kpi) => (
          <Grid key={kpi.id} size={{ xs: 12, md: 3 }}>
            <KpiCard kpi={kpi} />
          </Grid>
        ))}
      </Grid>

      <Card sx={{ p: 2.5 }}>
        <Typography variant="subtitle1" sx={{ mb: 2, fontWeight: 700 }}>
          Programs at a glance
        </Typography>
        <Stack spacing={1.5}>
          {spotlight.map((program) => (
            <Stack
              key={program.id}
              direction="row"
              sx={{
                py: 1.25,
                borderBottom: "1px solid",
                borderColor: "divider", "&:last-of-type": { borderBottom: "none" },
                alignItems: "center",
                justifyContent: "space-between"
              }}
            >
              <Stack>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {program.name}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {program.region} · {program.projectsCount} projects · Lead: {program.lead}
                </Typography>
              </Stack>
              <Stack direction="row" spacing={2} sx={{ alignItems: "center" }}>
                <Chip label={`${program.progress}% complete`} size="small" variant="outlined" />
                <StatusChip status={program.status} />
              </Stack>
            </Stack>
          ))}
        </Stack>
      </Card>
    </>
  );
}
