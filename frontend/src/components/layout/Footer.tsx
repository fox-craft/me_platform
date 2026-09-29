import { Box, Stack, Typography } from "@mui/material";

export function Footer() {
  return (
    <Box
      component="footer"
      sx={{
        px: { xs: 2, md: 3 },
        py: 1,
        borderTop: "1px solid",
        borderColor: "divider",
        bgcolor: "background.paper",
      }}
    >
      <Stack direction={{ xs: "column", sm: "row" }} spacing={0.5} sx={{ justifyContent: "space-between" }}>
        <Typography variant="caption" color="text.secondary">
          © {new Date().getFullYear()} International Institute of Tropical Agriculture
        </Typography>
        <Typography variant="caption" color="text.secondary">
          M&amp;E Platform v0.1.0
        </Typography>
      </Stack>
    </Box>
  );
}
