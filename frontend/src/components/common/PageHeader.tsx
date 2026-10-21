"use client";

import { useState } from "react";
import { usePathname } from "next/navigation";
import { Box, IconButton, Popover, Stack, Typography } from "@mui/material";
import HelpOutlineIcon from "@mui/icons-material/HelpOutlineRounded";

const SCALE = [
  { color: "statusOnTrack.main", label: "On track", rule: "Value is at or above the target (100%+)." },
  { color: "statusAtRisk.main", label: "At risk", rule: "Value is 80–99% of the target." },
  { color: "statusDelayed.main", label: "Off track", rule: "Value is below 80% of the target." },
];

function StatusLegend() {
  const [anchor, setAnchor] = useState<HTMLElement | null>(null);

  return (
    <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", pt: 0.5 }}>
      {SCALE.map((s) => (
        <Stack key={s.label} direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
          <Box sx={{ width: 8, height: 8, borderRadius: "50%", bgcolor: s.color }} />
          <Typography variant="caption" color="text.secondary">
            {s.label}
          </Typography>
        </Stack>
      ))}
      <IconButton
        size="small"
        aria-label="How KPI status is scored"
        onClick={(e) => setAnchor(e.currentTarget)}
        sx={{ p: 0.25 }}
      >
        <HelpOutlineIcon sx={{ fontSize: 16 }} />
      </IconButton>
      <Popover
        open={Boolean(anchor)}
        anchorEl={anchor}
        onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "left" }}
      >
        <Stack spacing={1.25} sx={{ p: 2, maxWidth: 320 }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 700 }}>
            KPI scoring scale
          </Typography>
          <Typography variant="caption" color="text.secondary">
            Each KPI is scored by comparing its latest value with its target.
          </Typography>
          {SCALE.map((s) => (
            <Stack key={s.label} direction="row" spacing={1} sx={{ alignItems: "flex-start" }}>
              <Box sx={{ width: 10, height: 10, mt: 0.5, borderRadius: "50%", bgcolor: s.color, flexShrink: 0 }} />
              <Box>
                <Typography variant="body2" sx={{ fontWeight: 600 }}>
                  {s.label}
                </Typography>
                <Typography variant="caption" color="text.secondary">
                  {s.rule}
                </Typography>
              </Box>
            </Stack>
          ))}
          <Typography variant="caption" color="text.secondary">
            KPIs without a target or data are shown as “No target”.
          </Typography>
        </Stack>
      </Popover>
    </Stack>
  );
}

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description?: React.ReactNode;
  action?: React.ReactNode;
}) {
  // the KPI scoring legend means nothing on the IAM pages
  const showLegend = !usePathname().startsWith("/admin/iam");
  return (
    <Stack direction="row" spacing={2} sx={{ mb: 3, justifyContent: "space-between", alignItems: "flex-start" }}>
      <Stack spacing={0.5}>
        <Typography variant="h5" sx={{ fontWeight: 700 }}>
          {title}
        </Typography>
        {description && (
          <Typography variant="body2" color="text.secondary">
            {description}
          </Typography>
        )}
        {showLegend && <StatusLegend />}
      </Stack>
      {action}
    </Stack>
  );
}
