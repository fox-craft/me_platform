"use client";

import { Box, Stack, Typography } from "@mui/material";
import Image from "next/image";

export function Logo({ collapsed = false }: { collapsed?: boolean }) {
  return (
    <Stack direction="row" spacing={1.25} sx={{ overflow: "hidden", alignItems: "center" }}>
      {collapsed ?
        <Box sx={{ flexShrink: 0, lineHeight: 0 }}>
          <Image src="/mark.png" alt="IITA Data Collection and M&E Platform" width={36} height={36} priority style={{ borderRadius: 8 }} />
        </Box>
        :
        <Box sx={{ flexShrink: 0, lineHeight: 0 }}>
          <Image src="/IITA_Logo.png" alt="IITA Data Collection and M&E Platform" width={200} height={63} priority />
        </Box>
      }

      {/* {!collapsed && (
        <Stack sx={{ minWidth: 0 }}>
          <Typography
            variant="subtitle1"
            sx={{ color: "common.white", lineHeight: 1.1, fontWeight: 700, whiteSpace: "nowrap" }}
          >
            IITA M&amp;E
          </Typography>
          <Typography variant="caption" sx={{ color: "rgba(255,255,255,0.6)", whiteSpace: "nowrap" }}>
            Monitoring &amp; Evaluation
          </Typography>
        </Stack>
      )} */}
    </Stack>
  );
}
