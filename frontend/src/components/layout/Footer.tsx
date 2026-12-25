import { Box, Stack, Typography } from "@mui/material";
import { DevelopedBy } from "./DevelopedBy";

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
          © {new Date().getFullYear()} Integrated Data Collection and M&amp;E System · Demo
        </Typography>
        <DevelopedBy height={22} />
      </Stack>
    </Box>
  );
}
