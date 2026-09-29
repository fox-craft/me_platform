import { Card, Stack, Typography } from "@mui/material";
import SummarizeRoundedIcon from "@mui/icons-material/SummarizeRounded";
import { PageHeader } from "@/components/common/PageHeader";

export default function ReportsPage() {
  return (
    <>
      <PageHeader title="Reports" description="Generate and export institutional, program, and donor reports." />
      <Card sx={{ p: 6 }}>
        <Stack spacing={1.5} sx={{ textAlign: "center", alignItems: "center" }}>
          <SummarizeRoundedIcon sx={{ fontSize: 40, color: "text.disabled" }} />
          <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
            Report builder is coming soon
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ maxWidth: 420 }}>
            This is where staff will assemble donor and institutional reports from live KPI data. Once the
            reporting API ships on the backend, this page will list saved report templates and a builder flow.
          </Typography>
        </Stack>
      </Card>
    </>
  );
}
