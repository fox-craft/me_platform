import { Grid } from "@mui/material";
import { PageHeader } from "@/components/common/PageHeader";
import { KpiCard } from "@/components/common/KpiCard";
import { PROGRAM_KPIS } from "@/lib/mocks/fixtures";
import { InstitutionKpiOverview } from "@/components/kpi/InstitutionKpiOverview";

export default function ProgramKpisPage() {
  return (
    <>
      <PageHeader
        title="Program KPIs"
        description="Cross-program indicators aggregated from individual project reporting."
      />
      <Grid container spacing={2.5}>
        {PROGRAM_KPIS.map((kpi) => (
          <Grid key={kpi.id} size={{xs: 12, sm: 6, md: 3}}>
            <KpiCard kpi={kpi} />
          </Grid>
        ))}
      </Grid>
    </>
  );
}
