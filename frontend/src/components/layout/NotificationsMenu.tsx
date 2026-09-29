"use client";

import * as React from "react";
import {
  Badge,
  Box,
  Divider,
  IconButton,
  List,
  ListItem,
  ListItemText,
  Popover,
  Stack,
  Typography,
} from "@mui/material";
import NotificationsRoundedIcon from "@mui/icons-material/NotificationsRounded";
import { apiGet } from "@/lib/api-client";
import type { NotificationItem } from "@/types/index";

function timeAgo(iso: string): string {
  const diffMs = Date.now() - new Date(iso).getTime();
  const hours = Math.round(diffMs / 3_600_000);
  if (hours < 1) return "Just now";
  if (hours < 24) return `${hours}h ago`;
  return `${Math.round(hours / 24)}d ago`;
}

export function NotificationsMenu() {
  const [items, setItems] = React.useState<NotificationItem[]>([]);
  const [anchorEl, setAnchorEl] = React.useState<null | HTMLElement>(null);

  React.useEffect(() => {
    apiGet<NotificationItem[]>("/notifications").then(setItems).catch(() => setItems([]));
  }, []);

  const unread = items.filter((n) => !n.read).length;

  return (
    <>
      <IconButton onClick={(e) => setAnchorEl(e.currentTarget)} aria-label="Notifications">
        <Badge badgeContent={unread} color="primary">
          <NotificationsRoundedIcon />
        </Badge>
      </IconButton>
      <Popover
        open={Boolean(anchorEl)}
        anchorEl={anchorEl}
        onClose={() => setAnchorEl(null)}
        anchorOrigin={{ vertical: "bottom", horizontal: "right" }}
        transformOrigin={{ vertical: "top", horizontal: "right" }}
        slotProps={{ paper: { sx: { width: 360, maxHeight: 420 } } }}
      >
        <Stack direction="row" sx={{ px: 2, py: 1.5, justifyContent: "space-between", alignItems: "center" }}>
          <Typography variant="subtitle2">Notifications</Typography>
          <Typography variant="caption" color="text.secondary">
            {unread} unread
          </Typography>
        </Stack>
        <Divider />
        {items.length === 0 ? (
          <Box sx={{ px: 2, py: 4, textAlign: "center" }}>
            <Typography variant="body2" color="text.secondary">
              You&apos;re all caught up.
            </Typography>
          </Box>
        ) : (
          <List disablePadding>
            {items.map((item) => (
              <ListItem
                key={item.id}
                sx={{
                  alignItems: "flex-start",
                  borderBottom: "1px solid",
                  borderColor: "divider",
                  bgcolor: item.read ? "transparent" : "action.hover",
                }}
              >
                <ListItemText
                  primary={item.title}
                  secondary={
                    <>
                      <Typography component="span" variant="body2" sx={{ color: "text.secondary", display: "block" }}>
                        {item.description}
                      </Typography>
                      <Typography component="span" variant="caption" color="text.disabled">
                        {timeAgo(item.timestamp)}
                      </Typography>
                    </>
                  }
                  slotProps={{ primary: { sx: { fontWeight: 600 }, variant: "body2" } }}
                />
              </ListItem>
            ))}
          </List>
        )}
      </Popover>
    </>
  );
}
