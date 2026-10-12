"use client";

import * as React from "react";
import Link from "next/link";
import { Box, ButtonBase, IconButton, Popover, Stack, Tooltip, Typography } from "@mui/material";
import AppsRoundedIcon from "@mui/icons-material/AppsRounded";
import { ICONS } from "./icon-registry";
import { useLauncherApps } from "@/lib/launcher/context";
import { visibleApps } from "@/lib/launcher/home";
import { usePermissions } from "@/lib/permissions";
import type { LauncherApp } from "@/lib/launcher/apps";

/**
 * The app launcher ("waffle" menu) in the global top bar: every platform app the user may
 * open. Apps on other subdomains (data collection, account) share the Keycloak sign-in, so
 * moving between them needs no second login.
 */
export function AppLauncher() {
  const apps = useLauncherApps();
  const { user } = usePermissions();
  const [anchorEl, setAnchorEl] = React.useState<HTMLElement | null>(null);
  const mine = visibleApps(user, apps);
  if (mine.length === 0) return null;

  return (
    <>
      <Tooltip title="Apps">
        <IconButton
          aria-label="Open app launcher"
          aria-haspopup="dialog"
          aria-expanded={Boolean(anchorEl)}
          onClick={(e) => setAnchorEl(e.currentTarget)}
        >
          <AppsRoundedIcon />
        </IconButton>
      </Tooltip>
      <Popover
        open={Boolean(anchorEl)}
        anchorEl={anchorEl}
        onClose={() => setAnchorEl(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
        transformOrigin={{ vertical: "top", horizontal: "right" }}
        slotProps={{ paper: { sx: { mt: 1, p: 1.5, width: 336, maxWidth: "calc(100vw - 32px)", borderRadius: 3 } } }}
      >
        <Typography variant="overline" color="text.secondary" sx={{ px: 1 }}>
          IITA M&amp;E apps
        </Typography>
        <AppGrid apps={mine} onOpen={() => setAnchorEl(null)} />
      </Popover>
    </>
  );
}

/** A grid of app tiles; also used on the "choose an app" page. */
export function AppGrid({ apps, onOpen }: { apps: LauncherApp[]; onOpen?: () => void }) {
  return (
    <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3, minmax(0, 1fr))", gap: 0.5 }}>
      {apps.map((app) => (
        <AppTile key={app.id} app={app} onOpen={onOpen} />
      ))}
    </Box>
  );
}

function AppTile({ app, onOpen }: { app: LauncherApp; onOpen?: () => void }) {
  const Icon = ICONS[app.icon] ?? ICONS.Dashboard;
  // apps on other subdomains (FormBuilder, account) open in a new tab, keeping the platform open
  const linkProps = app.external
    ? { component: "a" as const, href: app.href, target: "_blank", rel: "noopener noreferrer" }
    : { component: Link, href: app.href };
  return (
    <Tooltip title={app.external ? `${app.description} (opens in a new tab)` : app.description} placement="bottom" enterDelay={600}>
      <ButtonBase
        {...linkProps}
        onClick={onOpen}
        sx={{
          borderRadius: 2,
          p: 1.25,
          display: "flex",
          "&:hover, &:focus-visible": { bgcolor: "action.hover" },
        }}
      >
        <Stack spacing={1} sx={{ alignItems: "center", minWidth: 0 }}>
          <Box
            sx={{
              width: 44,
              height: 44,
              borderRadius: 2.5,
              bgcolor: app.color,
              color: "common.white",
              display: "grid",
              placeItems: "center",
            }}
          >
            <Icon />
          </Box>
          <Typography variant="caption" sx={{ fontWeight: 600, textAlign: "center", lineHeight: 1.2 }}>
            {app.label}
          </Typography>
        </Stack>
      </ButtonBase>
    </Tooltip>
  );
}
