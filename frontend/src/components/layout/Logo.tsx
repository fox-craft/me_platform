"use client";

import { Box, Stack, Typography } from "@mui/material";
import Image from "next/image";

export function Logo({ collapsed = false }: { collapsed?: boolean }) {
  return (
    <Stack direction="row" spacing={1.25} sx={{ overflow: "hidden", alignItems: "center" }}>
      {collapsed ?
        <Box sx={{ flexShrink: 0, lineHeight: 0 }}>
          <Image src="/mark.png" alt="Integrated Data Collection and M&E System" width={36} height={36} priority style={{ borderRadius: 8 }} />
        </Box>
        :
        <Box sx={{ flexShrink: 0, lineHeight: 0 }}>
          <Image src="/logo-light.png" alt="Integrated Data Collection and M&E System" width={200} height={63} priority />
        </Box>
      }

      {/* {!collapsed && (
        <Stack sx={{ minWidth: 0 }}>
          <Typography
            variant="subtitle1"
            sx={{ color: "common.white", lineHeight: 1.1, fontWeight: 700, whiteSpace: "nowrap" }}
          >
            M&amp;E System
          </Typography>
          <Typography variant="caption" sx={{ color: "rgba(255,255,255,0.6)", whiteSpace: "nowrap" }}>
            Monitoring &amp; Evaluation
          </Typography>
        </Stack>
      )} */}
    </Stack>
  );
}
