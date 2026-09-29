"use client";

import * as React from "react";
import { useSession } from "next-auth/react";
import { Box, Divider, Drawer, IconButton, List, Typography, useMediaQuery, useTheme } from "@mui/material";
import ChevronLeftRoundedIcon from "@mui/icons-material/ChevronLeftRounded";
import ChevronRightRoundedIcon from "@mui/icons-material/ChevronRightRounded";
import { VIEW_MENU, ADMIN_MENU } from "@/lib/constants/menu";
import { filterMenuByPermission } from "@/lib/permissions";
import type { SessionUser } from "@/types/index";
import { useSidebar, SIDEBAR_WIDTH, SIDEBAR_WIDTH_COLLAPSED } from "@/lib/layout/sidebar-context";
import { Logo } from "./Logo";
import { SidebarMenuItem } from "./SidebarMenuItem";
import { UserMenu } from "./UserMenu";

function SidebarContent({ collapsed, onToggle, onNavigate }: { collapsed: boolean; onToggle?: () => void; onNavigate?: () => void }) {
  const { data: session } = useSession();
  const user = session?.user as SessionUser | undefined;

  const viewItems = React.useMemo(() => filterMenuByPermission(VIEW_MENU, user), [user]);
  const adminItems = React.useMemo(() => filterMenuByPermission(ADMIN_MENU, user), [user]);

  return (
    <Box
      sx={{
        height: "100%",
        display: "flex",
        flexDirection: "column",
        bgcolor: "brand.navy",
      }}
    >
      {/* Top: branding + collapse toggle */}
      <Box
        sx={{
          display: "flex",
          alignItems: "center",
          justifyContent: collapsed ? "center" : "space-between",
          px: collapsed ? 1 : 2,
          py: 2.25,
          minHeight: 72,
        }}
      >
        <Logo collapsed={collapsed} />
        {onToggle && !collapsed && (
          <IconButton size="small" onClick={onToggle} sx={{ color: "rgba(255,255,255,0.7)" }} aria-label="Collapse navigation">
            <ChevronLeftRoundedIcon fontSize="small" />
          </IconButton>
        )}
      </Box>
      <Divider sx={{ borderColor: "rgba(255,255,255,0.09)" }} />

      {/* Middle: view-based navigation */}
      <Box sx={{ flex: 1, overflowY: "auto", overflowX: "hidden", py: 1 }}>
        <List component="nav" disablePadding>
          {viewItems.map((item) => (
            <SidebarMenuItem key={item.id} item={item} collapsed={collapsed} onNavigate={onNavigate} />
          ))}
        </List>

        {adminItems.length > 0 && (
          <>
            <Box sx={{ mt: 2, mb: 0.5, px: collapsed ? 0 : 2.5 }}>
              {!collapsed && (
                <Typography variant="caption" sx={{ color: "rgba(255,255,255,0.4)", fontWeight: 600 }}>
                  Admin
                </Typography>
              )}
              {collapsed && <Divider sx={{ borderColor: "rgba(255,255,255,0.09)", mx: 1.5 }} />}
            </Box>
            <List component="nav" disablePadding>
              {adminItems.map((item) => (
                <SidebarMenuItem key={item.id} item={item} collapsed={collapsed} onNavigate={onNavigate} />
              ))}
            </List>
          </>
        )}
      </Box>

      {/* Collapsed: re-show the expand chevron above the avatar */}
      {collapsed && onToggle && (
        <Box sx={{ display: "flex", justifyContent: "center", pb: 0.5 }}>
          <IconButton size="small" onClick={onToggle} sx={{ color: "rgba(255,255,255,0.7)" }} aria-label="Expand navigation">
            <ChevronRightRoundedIcon fontSize="small" />
          </IconButton>
        </Box>
      )}

      {/* Bottom: user avatar, name, and menu — always last */}
      <UserMenu collapsed={collapsed} />
    </Box>
  );
}

export function Sidebar() {
  const theme = useTheme();
  const isMobile = useMediaQuery(theme.breakpoints.down("md"));
  const { collapsed, toggleCollapsed, mobileOpen, setMobileOpen } = useSidebar();

  if (isMobile) {
    return (
      <Drawer
        variant="temporary"
        open={mobileOpen}
        onClose={() => setMobileOpen(false)}
        ModalProps={{ keepMounted: true }}
        sx={{ "& .MuiDrawer-paper": { width: SIDEBAR_WIDTH, border: "none" } }}
      >
        <SidebarContent collapsed={false} onNavigate={() => setMobileOpen(false)} />
      </Drawer>
    );
  }

  const width = collapsed ? SIDEBAR_WIDTH_COLLAPSED : SIDEBAR_WIDTH;

  return (
    <Drawer
      variant="permanent"
      sx={{
        width,
        flexShrink: 0,
        whiteSpace: "nowrap",
        transition: theme.transitions.create("width", { duration: theme.transitions.duration.shorter }),
        "& .MuiDrawer-paper": {
          width,
          boxSizing: "border-box",
          border: "none",
          overflowX: "hidden",
          transition: theme.transitions.create("width", { duration: theme.transitions.duration.shorter }),
        },
      }}
    >
      <SidebarContent collapsed={collapsed} onToggle={toggleCollapsed} />
    </Drawer>
  );
}
