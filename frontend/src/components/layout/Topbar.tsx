"use client";

import { Box, IconButton, Stack, Typography, useMediaQuery, useTheme } from "@mui/material";
import MenuRoundedIcon from "@mui/icons-material/MenuRounded";
import { PageBreadcrumbs, usePageTitle } from "./Breadcrumbs";
import { TopFilters } from "./TopFilters";
import { NotificationsMenu } from "./NotificationsMenu";
import { useSidebar } from "@/lib/layout/sidebar-context";

export function Topbar({ showFilters }: { showFilters: boolean }) {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down("md"));
  const { setMobileOpen } = useSidebar();
  const title = usePageTitle();

  return (
    <Box
      component="header"
      sx={{
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: 2,
        px: { xs: 2, md: 3 },
        py: 1.5,
        minHeight: 76,
        borderBottom: "1px solid",
        borderColor: "divider",
        bgcolor: "background.paper",
        position: "sticky",
        top: 0,
        zIndex: (t) => t.zIndex.appBar,
      }}
    >
      <Stack direction="row" spacing={1} sx={{ minWidth: 0, alignItems:"center" }}>
        {isMobile && (
          <IconButton onClick={() => setMobileOpen(true)} aria-label="Open navigation" edge="start">
            <MenuRoundedIcon />
          </IconButton>
        )}
        <Stack sx={{ minWidth: 0 }}>
          <Typography variant="h6" noWrap sx={{ lineHeight: 1.2 }}>
            {title}
          </Typography>
          <Box sx={{ display: { xs: "none", sm: "block" } }}>
            <PageBreadcrumbs />
          </Box>
        </Stack>
      </Stack>

      <Stack direction="row" spacing={1.5} sx={{ flexShrink: 0, alignItems:"center" }}>
        {showFilters && (
          <Box sx={{ display: { xs: "none", lg: "flex" } }}>
            <TopFilters />
          </Box>
        )}
        <NotificationsMenu />
      </Stack>
    </Box>
  );
}
