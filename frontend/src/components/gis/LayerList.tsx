"use client";

import {
  Box,
  IconButton,
  Stack,
  Switch,
  ToggleButton,
  ToggleButtonGroup,
  Tooltip,
  Typography,
} from "@mui/material";
import { alpha } from "@mui/material/styles";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import ScatterPlotRoundedIcon from "@mui/icons-material/ScatterPlotRounded";
import BubbleChartRoundedIcon from "@mui/icons-material/BubbleChartRounded";
import CheckCircleRoundedIcon from "@mui/icons-material/CheckCircleRounded";
import { BASEMAPS, glass, OVERLAY_GAP, TOOLBAR_WIDTH, type LayerStyle, type OverlayLayer } from "./map-config";

function SectionTitle({ children }: { children: React.ReactNode }) {
  return (
    <Typography
      variant="overline"
      sx={{ color: "text.secondary", fontWeight: 700, letterSpacing: 0.8, lineHeight: 2 }}
    >
      {children}
    </Typography>
  );
}

/** Layer list: overlays (toggle on/off, points or clusters) and free basemaps. */
export function LayerList({
  overlays,
  onToggleOverlay,
  onStyleChange,
  basemapId,
  onBasemapChange,
  onClose,
}: {
  overlays: OverlayLayer[];
  onToggleOverlay: (id: string) => void;
  onStyleChange: (id: string, style: LayerStyle) => void;
  basemapId: string;
  onBasemapChange: (id: string) => void;
  onClose: () => void;
}) {
  return (
    <Box
      role="dialog"
      aria-label="Layers"
      sx={[
        glass,
        {
          position: "absolute",
          top: OVERLAY_GAP,
          right: TOOLBAR_WIDTH + OVERLAY_GAP * 2,
          zIndex: 1000,
          width: { xs: `calc(100% - ${TOOLBAR_WIDTH + OVERLAY_GAP * 3}px)`, sm: 300 },
          maxHeight: `calc(100% - ${OVERLAY_GAP * 2}px)`,
          overflowY: "auto",
          p: 1.5,
        },
      ]}
    >
      <Stack direction="row" sx={{ alignItems: "center", justifyContent: "space-between", mb: 0.5 }}>
        <Typography variant="subtitle2">Layers</Typography>
        <IconButton size="small" onClick={onClose} aria-label="Close layers">
          <CloseRoundedIcon fontSize="small" />
        </IconButton>
      </Stack>

      <SectionTitle>Overlays</SectionTitle>
      <Stack spacing={1} sx={{ mb: 1.5 }}>
        {overlays.map((layer) => (
          <Box
            key={layer.id}
            sx={(theme) => ({
              p: 1,
              borderRadius: 1.5,
              border: `1px solid ${alpha(theme.palette.text.primary, 0.1)}`,
              opacity: layer.visible ? 1 : 0.7,
            })}
          >
            <Stack direction="row" sx={{ alignItems: "center", gap: 1 }}>
              <Box sx={{ flex: 1, minWidth: 0 }}>
                <Typography variant="body2" sx={{ fontWeight: 600 }} noWrap>
                  {layer.label}
                </Typography>
                <Typography variant="caption" color="text.secondary" sx={{ display: "block", lineHeight: 1.3 }}>
                  {layer.description}
                </Typography>
              </Box>
              <Switch
                size="small"
                checked={layer.visible}
                onChange={() => onToggleOverlay(layer.id)}
                slotProps={{ input: { "aria-label": `Show ${layer.label}` } }}
              />
            </Stack>
            <ToggleButtonGroup
              exclusive
              size="small"
              fullWidth
              value={layer.style}
              disabled={!layer.visible}
              onChange={(_, style: LayerStyle | null) => style && onStyleChange(layer.id, style)}
              aria-label={`${layer.label} style`}
              sx={{ mt: 1, "& .MuiToggleButton-root": { py: 0.25, gap: 0.75, fontSize: 12 } }}
            >
              <ToggleButton value="points" aria-label="Points (vector tiles)">
                <ScatterPlotRoundedIcon sx={{ fontSize: 16 }} /> Points
              </ToggleButton>
              <ToggleButton value="clusters" aria-label="Clusters (GeoJSON)">
                <BubbleChartRoundedIcon sx={{ fontSize: 16 }} /> Clusters
              </ToggleButton>
            </ToggleButtonGroup>
          </Box>
        ))}
      </Stack>

      <SectionTitle>Basemap</SectionTitle>
      <Box sx={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: 1 }}>
        {BASEMAPS.map((b) => {
          const selected = b.id === basemapId;
          return (
            <Tooltip key={b.id} title={b.label}>
              <Box
                component="button"
                type="button"
                onClick={() => onBasemapChange(b.id)}
                aria-pressed={selected}
                sx={(theme) => ({
                  all: "unset",
                  cursor: "pointer",
                  borderRadius: 1.5,
                  p: 0.5,
                  textAlign: "center",
                  outline: selected ? `2px solid ${theme.palette.primary.main}` : `1px solid ${alpha(theme.palette.text.primary, 0.12)}`,
                  "&:hover": { bgcolor: alpha(theme.palette.text.primary, 0.06) },
                  "&:focus-visible": { outline: `2px solid ${theme.palette.primary.main}` },
                })}
              >
                <Box
                  sx={{
                    position: "relative",
                    height: 36,
                    borderRadius: 1,
                    bgcolor: b.swatch,
                    backgroundImage: `url(${b.url.replace("{s}", "a").replace("{r}", "").replace("{z}", "3").replace("{x}", "4").replace("{y}", "3")})`,
                    backgroundSize: "cover",
                    backgroundPosition: "center",
                  }}
                >
                  {selected && (
                    <CheckCircleRoundedIcon
                      sx={{ position: "absolute", top: 2, right: 2, fontSize: 14, color: "primary.main", bgcolor: "#fff", borderRadius: "50%" }}
                    />
                  )}
                </Box>
                <Typography variant="caption" noWrap sx={{ display: "block", mt: 0.25, fontWeight: selected ? 700 : 500 }}>
                  {b.label}
                </Typography>
              </Box>
            </Tooltip>
          );
        })}
      </Box>
    </Box>
  );
}
