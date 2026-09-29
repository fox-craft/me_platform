"use client";

import { Box, LinearProgress, Typography } from "@mui/material";
import { glass } from "./map-config";

/** Title and subtitle floating over the map's top left (placed by the overlay stack). */
export function MapHeader({ title, subtitle, loading }: { title: string; subtitle?: React.ReactNode; loading?: boolean }) {
  return (
    <Box sx={[glass, { position: "relative", overflow: "hidden", px: 2, py: 1.25 }]}>
      <Typography variant="h6" component="h1" sx={{ lineHeight: 1.25 }}>
        {title}
      </Typography>
      {subtitle && (
        <Typography variant="body2" color="text.secondary">
          {subtitle}
        </Typography>
      )}
      {loading && <LinearProgress sx={{ position: "absolute", left: 0, right: 0, bottom: 0, height: 2 }} />}
    </Box>
  );
}
