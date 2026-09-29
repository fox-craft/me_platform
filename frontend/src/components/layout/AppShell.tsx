"use client";

import { Box } from "@mui/material";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";
import { Footer } from "./Footer";

export function AppShell({ showFilters, children }: { showFilters: boolean; children: React.ReactNode }) {
  return (
    <Box sx={{ display: "flex", minHeight: "100vh" }}>
      <Sidebar />
      <Box
        component="main"
        sx={{
          flex: 1,
          minWidth: 0,
          display: "flex",
          flexDirection: "column",
          minHeight: "100vh",
          bgcolor: "background.default",
        }}
      >
        <Topbar showFilters={showFilters} />
        {/* flex column: pages stack as before, and a page with flex: 1 (the GIS map) fills the
            height left between the top bar and the footer without scrolling the page */}
        <Box sx={{ flex: 1, p: { xs: 2, md: 3 }, display: "flex", flexDirection: "column", minHeight: 0 }}>
          {children}
        </Box>
        <Footer />
      </Box>
    </Box>
  );
}
