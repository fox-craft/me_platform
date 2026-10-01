"use client";

import * as React from "react";
import NextLink from "next/link";
import { usePathname } from "next/navigation";
import {
  Box,
  Collapse,
  List,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Tooltip,
} from "@mui/material";
import ExpandLessRounded from "@mui/icons-material/ExpandLessRounded";
import ExpandMoreRounded from "@mui/icons-material/ExpandMoreRounded";
import FiberManualRecordRoundedIcon from "@mui/icons-material/FiberManualRecordRounded";
import type { MenuItem } from "@/types/index";
import { ADMIN_MENU, VIEW_MENU } from "@/lib/constants/menu";
import { ICONS } from "./icon-registry";

/** Every page the menus link to, to tell a page of its own from a sub-page of another item. */
const MENU_HREFS = [...VIEW_MENU, ...ADMIN_MENU].flatMap((item) => [item, ...(item.children ?? [])])
  .map((item) => item.href)
  .filter((href): href is string => !!href);

const matches = (href: string, pathname: string) => pathname === href || pathname.startsWith(`${href}/`);

function isItemActive(item: MenuItem, pathname: string): boolean {
  // a page under this item's path that has a menu item of its own (e.g. Compare under the KPIs
  // overview) belongs to that item, not this one
  if (
    item.href &&
    matches(item.href, pathname) &&
    !MENU_HREFS.some((href) => href.length > item.href!.length && matches(href, pathname))
  ) {
    return true;
  }
  return item.children?.some((child) => isItemActive(child, pathname)) ?? false;
}

export function SidebarMenuItem({
  item,
  collapsed,
  depth = 0,
  onNavigate,
}: {
  item: MenuItem;
  collapsed: boolean;
  depth?: number;
  onNavigate?: () => void;
}) {
  const pathname = usePathname();
  const active = isItemActive(item, pathname);
  const [openOverride, setOpenOverride] = React.useState<boolean | null>(null);
  const open = openOverride ?? active;

  const Icon = item.icon ? ICONS[item.icon] : undefined;
  const hasChildren = !!item.children?.length;

  const button = hasChildren ? (
    <ListItemButton
      onClick={() => setOpenOverride(!open)}
      selected={false}
      sx={{
        borderRadius: 1.5,
        mx: 1,
        my: 0.25,
        pl: collapsed ? 1.5 : 1.5 + depth * 1.5,
        color: "rgba(255,255,255,0.82)",
        justifyContent: collapsed ? "center" : "flex-start",
        position: "relative",
        "&::before": {
          content: '""',
          position: "absolute",
          left: 0,
          top: 6,
          bottom: 6,
          width: 3,
          borderRadius: 4,
          backgroundColor: active ? "primary.main" : "transparent",
        },
        "&:hover": { backgroundColor: "rgba(255,255,255,0.06)" },
      }}
    >
      {Icon ? (
        <ListItemIcon sx={{ minWidth: collapsed ? 0 : 36, color: "inherit" }}>
          <Icon fontSize="small" />
        </ListItemIcon>
      ) : depth > 0 ? (
        <ListItemIcon sx={{ minWidth: collapsed ? 0 : 36, color: "inherit" }}>
          <FiberManualRecordRoundedIcon sx={{ fontSize: 7 }} />
        </ListItemIcon>
      ) : null}
      {!collapsed && (
        <ListItemText
          primary={item.label}
          slotProps={{ primary: { sx: { fontSize: 14, fontWeight: active ? 600 : 500 } } }}
        />
      )}
      {!collapsed && (open ? <ExpandLessRounded fontSize="small" /> : <ExpandMoreRounded fontSize="small" />)}
    </ListItemButton>
  ) : (
    <ListItemButton
      component={NextLink}
      href={item.href ?? "#"}
      onClick={onNavigate}
      selected={active}
      sx={{
        borderRadius: 1.5,
        mx: 1,
        my: 0.25,
        pl: collapsed ? 1.5 : 1.5 + depth * 1.5,
        color: "rgba(255,255,255,0.82)",
        justifyContent: collapsed ? "center" : "flex-start",
        position: "relative",
        "&::before": {
          content: '""',
          position: "absolute",
          left: 0,
          top: 6,
          bottom: 6,
          width: 3,
          borderRadius: 4,
          backgroundColor: active ? "primary.main" : "transparent",
        },
        "&:hover": { backgroundColor: "rgba(255,255,255,0.06)" },
        "&.Mui-selected": {
          backgroundColor: "rgba(242,101,34,0.14)",
          color: "common.white",
        },
        "&.Mui-selected:hover": { backgroundColor: "rgba(242,101,34,0.2)" },
      }}
    >
      {Icon ? (
        <ListItemIcon sx={{ minWidth: collapsed ? 0 : 36, color: "inherit" }}>
          <Icon fontSize="small" />
        </ListItemIcon>
      ) : depth > 0 ? (
        <ListItemIcon sx={{ minWidth: collapsed ? 0 : 36, color: "inherit" }}>
          <FiberManualRecordRoundedIcon sx={{ fontSize: 7 }} />
        </ListItemIcon>
      ) : null}
      {!collapsed && (
        <ListItemText
          primary={item.label}
          slotProps={{ primary: { sx: { fontSize: 14, fontWeight: active ? 600 : 500 } } }}
        />
      )}
    </ListItemButton>
  );

  return (
    <Box>
      {collapsed && !hasChildren ? (
        <Tooltip title={item.label} placement="right">
          <span>{button}</span>
        </Tooltip>
      ) : (
        button
      )}
      {hasChildren && (
        <Collapse in={collapsed ? false : open} timeout="auto" unmountOnExit>
          <List component="div" disablePadding>
            {item.children!.map((child) => (
              <SidebarMenuItem key={child.id} item={child} collapsed={collapsed} depth={depth + 1} onNavigate={onNavigate} />
            ))}
          </List>
        </Collapse>
      )}
    </Box>
  );
}
