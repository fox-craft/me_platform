"use client";

import * as React from "react";
import { useSession } from "next-auth/react";
import {
  Avatar,
  Box,
  Divider,
  ListItemIcon,
  ListItemText,
  Menu,
  MenuItem,
  Stack,
  Switch,
  Typography,
  ButtonBase,
} from "@mui/material";
import UnfoldMoreRoundedIcon from "@mui/icons-material/UnfoldMoreRounded";
import ManageAccountsRoundedIcon from "@mui/icons-material/ManageAccountsRounded";
import AccountCircleRoundedIcon from "@mui/icons-material/AccountCircleRounded";
import DarkModeRoundedIcon from "@mui/icons-material/DarkModeRounded";
import LogoutRoundedIcon from "@mui/icons-material/LogoutRounded";
import { useColorMode } from "@/lib/theme/theme-context";
import { useLauncherApps } from "@/lib/launcher/context";
import { ProfileDialog } from "./ProfileDialog";

function initials(name?: string | null) {
  if (!name) return "U";
  return name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function UserMenu({ collapsed }: { collapsed: boolean }) {
  const { data: session } = useSession();
  const { mode, toggleMode } = useColorMode();
  // Keycloak's account console: password, two-factor, sessions
  const accountUrl = useLauncherApps().find((app) => app.id === "account")?.href;
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);
  const [profileOpen, setProfileOpen] = React.useState(false);

  const user = session?.user;
  const roleLabel = user?.roles?.map((r) => r.replaceAll("_", " ")).join(", ") ?? "";

  return (
    <Box sx={{ px: 1, py: 1.25, borderTop: "1px solid rgba(255,255,255,0.09)" }}>
      <ButtonBase
        onClick={(e) => setAnchorEl(e.currentTarget)}
        sx={{
          width: "100%",
          display: "flex",
          alignItems: "center",
          gap: 1,
          p: 1,
          borderRadius: 1.5,
          justifyContent: collapsed ? "center" : "flex-start",
          "&:hover": { backgroundColor: "rgba(255,255,255,0.06)" },
        }}
      >
        <Avatar src={user?.image ?? undefined} sx={{ width: 34, height: 34, bgcolor: "primary.main", fontSize: 14 }}>
          {initials(user?.name)}
        </Avatar>
        {!collapsed && (
          <>
            <Stack sx={{ minWidth: 0, flex: 1, textAlign: "left" }}>
              <Typography noWrap variant="body2" sx={{ color: "common.white", fontWeight: 600, lineHeight: 1.2 }}>
                {user?.name ?? "Signed-in user"}
              </Typography>
              <Typography noWrap variant="caption" sx={{ color: "rgba(255,255,255,0.55)", textTransform: "capitalize" }}>
                {roleLabel.toLowerCase()}
              </Typography>
            </Stack>
            <UnfoldMoreRoundedIcon sx={{ color: "rgba(255,255,255,0.55)", fontSize: 18 }} />
          </>
        )}
      </ButtonBase>

      <Menu
        anchorEl={anchorEl}
        open={open}
        onClose={() => setAnchorEl(null)}
        anchorOrigin={{ vertical: "top", horizontal: "right" }}
        transformOrigin={{ vertical: "bottom", horizontal: "left" }}
        slotProps={{ paper: { sx: { minWidth: 240, mt: -1 } } }}
      >
        <Box sx={{ px: 2, py: 1.5 }}>
          <Typography variant="subtitle2" noWrap>
            {user?.name}
          </Typography>
          <Typography variant="caption" color="text.secondary" noWrap component="div">
            {user?.email ?? "—"}
          </Typography>
          {user?.entity?.name && (
            <Typography variant="caption" color="text.secondary" noWrap component="div">
              {user.entity.name}
            </Typography>
          )}
        </Box>
        <Divider />
        <MenuItem
          onClick={() => {
            setAnchorEl(null);
            setProfileOpen(true);
          }}
        >
          <ListItemIcon>
            <AccountCircleRoundedIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>View profile</ListItemText>
        </MenuItem>
        {accountUrl && (
          <MenuItem component="a" href={accountUrl} target="_blank" rel="noopener noreferrer" onClick={() => setAnchorEl(null)}>
            <ListItemIcon>
              <ManageAccountsRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Account &amp; security</ListItemText>
          </MenuItem>
        )}
        <MenuItem onClick={toggleMode}>
          <ListItemIcon>
            <DarkModeRoundedIcon fontSize="small" />
          </ListItemIcon>
          <ListItemText>Dark mode</ListItemText>
          <Switch size="small" checked={mode === "dark"} onChange={toggleMode} onClick={(e) => e.stopPropagation()} />
        </MenuItem>
        <Divider />
        {/* ends the Keycloak session too, so every app that shares it is signed out */}
        <MenuItem component="a" href="/api/auth/federated-logout">
          <ListItemIcon>
            <LogoutRoundedIcon fontSize="small" color="error" />
          </ListItemIcon>
          <ListItemText sx={{ color: "error.main" }}>Sign out</ListItemText>
        </MenuItem>
      </Menu>
      {/* mounted per open, so each look at the profile reads fresh data */}
      {profileOpen && <ProfileDialog onClose={() => setProfileOpen(false)} />}
    </Box>
  );
}
