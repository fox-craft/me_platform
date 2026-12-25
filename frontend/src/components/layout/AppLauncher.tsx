"use client";

import * as React from "react";
import Link from "next/link";
import {
  Box,
  ButtonBase,
  IconButton,
  Popover,
  Stack,
  Tooltip,
  Typography,
} from "@mui/material";
import AppsRoundedIcon from "@mui/icons-material/AppsRounded";
import { ICONS } from "./icon-registry";
import { useLauncherApps } from "@/lib/launcher/context";
import { canOpen } from "@/lib/launcher/home";
import { usePermissions } from "@/lib/permissions";
import type { LauncherApp } from "@/lib/launcher/apps";

/**
 * The app launcher ("waffle" menu) in the global top bar: every platform app, the ones the user
 * may not open shown disabled. Apps on other subdomains (data collection, account) share the Keycloak sign-in, so
 * moving between them needs no second login.
 */
export function AppLauncher() {
  const apps = useLauncherApps();
  const [anchorEl, setAnchorEl] = React.useState<HTMLElement | null>(null);
  if (apps.length === 0) return null;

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
        slotProps={{
          paper: {
            sx: {
              mt: 1,
              p: 1.5,
              width: 336,
              maxWidth: "calc(100vw - 32px)",
              borderRadius: 3,
            },
          },
        }}
      >
        <Typography variant="overline" color="text.secondary" sx={{ px: 1 }}>
          Platform apps
        </Typography>
        <AppGrid apps={apps} onOpen={() => setAnchorEl(null)} />
      </Popover>
    </>
  );
}

/** A grid of app tiles; also used on the "choose an app" page. */
export function AppGrid({
  apps,
  onOpen,
}: {
  apps: LauncherApp[];
  onOpen?: () => void;
}) {
  const { user } = usePermissions();
  return (
    <Box
      sx={{
        display: "grid",
        gridTemplateColumns: "repeat(3, minmax(0, 1fr))",
        gap: 0.5,
      }}
    >
      {apps.map((app) => (
        <AppTile
          key={app.id}
          app={app}
          enabled={canOpen(user, app)}
          onOpen={onOpen}
        />
      ))}
    </Box>
  );
}

function AppTile({
  app,
  enabled,
  onOpen,
}: {
  app: LauncherApp;
  enabled: boolean;
  onOpen?: () => void;
}) {
  const Icon = ICONS[app.icon] ?? ICONS.Dashboard;
  // apps on other subdomains (FormBuilder, account) open in a new tab, keeping the platform open
  const linkProps = !enabled
    ? {}
    : app.external
      ? {
          component: "a" as const,
          href: app.href,
          target: "_blank",
          rel: "noopener noreferrer",
        }
      : { component: Link, href: app.href };
  return (
    <Tooltip
      title={
        enabled
          ? app.external
            ? `${app.description} (opens in a new tab)`
            : app.description
          : `${app.label}: your role doesn't give you access to this app`
      }
      placement="bottom"
      enterDelay={enabled ? 600 : 200}
    >
      {/* a span so the tooltip still shows on the disabled button */}
      <span style={{ display: "flex" }}>
        <ButtonBase
          {...linkProps}
          disabled={!enabled}
          onClick={enabled ? onOpen : undefined}
          sx={{
            borderRadius: 2,
            p: 1.25,
            display: "flex",
            width: "100%",
            "&:hover, &:focus-visible": { bgcolor: "action.hover" },
            "&.Mui-disabled": {
              opacity: 0.4,
              filter: "grayscale(1)",
              cursor: "not-allowed",
              pointerEvents: "auto",
            },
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
            <Typography
              variant="caption"
              sx={{ fontWeight: 600, textAlign: "center", lineHeight: 1.2 }}
            >
              {app.label}
            </Typography>
          </Stack>
        </ButtonBase>
      </span>
    </Tooltip>
  );
}
