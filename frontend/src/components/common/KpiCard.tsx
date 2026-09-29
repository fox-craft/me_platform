import { Card, Stack, Typography } from "@mui/material";
import TrendingUpRoundedIcon from "@mui/icons-material/TrendingUpRounded";
import TrendingDownRoundedIcon from "@mui/icons-material/TrendingDownRounded";
import TrendingFlatRoundedIcon from "@mui/icons-material/TrendingFlatRounded";
import type { KpiSummary } from "@/types/index";

const TREND_ICON = {
  up: TrendingUpRoundedIcon,
  down: TrendingDownRoundedIcon,
  flat: TrendingFlatRoundedIcon,
};

export function KpiCard({ kpi }: { kpi: KpiSummary }) {
  const TrendIcon = kpi.trend ? TREND_ICON[kpi.trend] : undefined;
  const trendColor = kpi.trend === "up" ? "statusOnTrack.main" : kpi.trend === "down" ? "statusDelayed.main" : "text.secondary";

  return (
    <Card sx={{ p: 2.5, height: "100%" }}>
      <Stack spacing={1.5}>
        <Typography variant="body2" color="text.secondary">
          {kpi.label}
        </Typography>
        <Typography variant="h4" className="tabular-nums" sx={{fontWeight: 700}}>
          {kpi.value}
        </Typography>
        <Stack direction="row" spacing={1} sx={{alignItems: "center"}}>
          {kpi.delta && (
            <Stack direction="row" spacing={0.5} sx={{ color: trendColor, alignItems: "center" }}>
              {TrendIcon && <TrendIcon fontSize="small" />}
              <Typography variant="caption" className="tabular-nums" sx={{ fontWeight: 600 }}>
                {kpi.delta}
              </Typography>
            </Stack>
          )}
          {kpi.target && (
            <Typography variant="caption" color="text.disabled">
              Target {kpi.target}
            </Typography>
          )}
        </Stack>
      </Stack>
    </Card>
  );
}
