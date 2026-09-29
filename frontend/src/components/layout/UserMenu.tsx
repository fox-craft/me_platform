"use client";

import * as React from "react";
import { useSession, signOut } from "next-auth/react";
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
import KeyRoundedIcon from "@mui/icons-material/KeyRounded";
import Link from "next/link";
import DarkModeRoundedIcon from "@mui/icons-material/DarkModeRounded";
import LogoutRoundedIcon from "@mui/icons-material/LogoutRounded";
import { useColorMode } from "@/lib/theme/theme-context";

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
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);
  const open = Boolean(anchorEl);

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
        {(!user?.authProvider || user.authProvider === "password" || user.authProvider === "credentials") && (
          <MenuItem component={Link} href="/account/password" onClick={() => setAnchorEl(null)}>
            <ListItemIcon>
              <KeyRoundedIcon fontSize="small" />
            </ListItemIcon>
            <ListItemText>Change password</ListItemText>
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
        <MenuItem onClick={() => signOut({ callbackUrl: "/login" })}>
          <ListItemIcon>
            <LogoutRoundedIcon fontSize="small" color="error" />
          </ListItemIcon>
          <ListItemText sx={{ color: "error.main" }}>Sign out</ListItemText>
        </MenuItem>
      </Menu>
    </Box>
  );
}
