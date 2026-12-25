import { Box, Typography } from "@mui/material";
import Image from "next/image";

/** "Developed by Amilen Africa" credit with the company logo. */
export function DevelopedBy({ height = 28 }: { height?: number }) {
  return (
    <Box sx={{ display: "inline-flex", alignItems: "center", gap: 1 }}>
      <Typography variant="caption" color="text.secondary">
        Developed by
      </Typography>
      <a href="https://amilen.africa" target="_blank" rel="noopener noreferrer" style={{ lineHeight: 0 }}>
        <Image
          src="/amilen-logo.png"
          alt="Amilen Africa"
          width={Math.round(height * (384 / 136))}
          height={height}
          style={{ height, width: "auto" }}
        />
      </a>
    </Box>
  );
}
