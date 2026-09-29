"use client";

import dynamic from "next/dynamic";
import { Box, CircularProgress } from "@mui/material";

// Leaflet needs `window`, so the map only ever renders in the browser
const GisMap = dynamic(() => import("./GisMap"), {
  ssr: false,
  loading: () => (
    <Box
      sx={{
        flex: 1,
        minHeight: 0,
        borderRadius: 2.5,
        border: "1px solid",
        borderColor: "divider",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
      }}
    >
      <CircularProgress size={28} />
    </Box>
  ),
});

/** Fills the space between the top bar and the footer; the map never scrolls the page. */
export function GisView() {
  return <GisMap />;
}
