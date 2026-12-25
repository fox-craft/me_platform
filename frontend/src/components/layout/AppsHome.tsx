"use client";

import { Box, Button, Card, Stack, Typography } from "@mui/material";
import Image from "next/image";
import { DevelopedBy } from "./DevelopedBy";
import { AppGrid } from "./AppLauncher";
import { canOpen } from "@/lib/launcher/home";
import { usePermissions } from "@/lib/permissions";
import type { LauncherApp } from "@/lib/launcher/apps";

/** "Choose an app" page for users without a single home app (see app/page.tsx). */
export function AppsHome({ apps, name }: { apps: LauncherApp[]; name: string | null }) {
  const { user } = usePermissions();
  return (
    <Box sx={{ minHeight: "100vh", display: "grid", placeItems: "center", p: 2, bgcolor: "background.default" }}>
      <Card sx={{ width: "100%", maxWidth: 480, p: { xs: 3, sm: 4 } }}>
        <Stack spacing={2.5}>
          <Image src="/logo.png" alt="Integrated Data Collection and M&E System" width={160} height={50} priority />
          <Stack spacing={0.5}>
            <Typography variant="h5">{name ? `Welcome, ${name}` : "Welcome"}</Typography>
            <Typography variant="body2" color="text.secondary">
              {apps.some((a) => a.id !== "account" && canOpen(user, a))
                ? "Choose where to go."
                : "Your account doesn't have access to any of the platform's apps yet. Ask your administrator to assign you a role."}
            </Typography>
          </Stack>
          <AppGrid apps={apps} />
          <DevelopedBy height={28} />
          <Button href="/api/auth/federated-logout" color="inherit" sx={{ alignSelf: "flex-start" }}>
            Sign out
          </Button>
        </Stack>
      </Card>
    </Box>
  );
}
