"use client";

import { Box, CircularProgress, Divider, IconButton, Tooltip } from "@mui/material";
import { alpha } from "@mui/material/styles";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import RemoveRoundedIcon from "@mui/icons-material/RemoveRounded";
import MyLocationRoundedIcon from "@mui/icons-material/MyLocationRounded";
import LayersRoundedIcon from "@mui/icons-material/LayersRounded";
import FormatListBulletedRoundedIcon from "@mui/icons-material/FormatListBulletedRounded";
import FilterAltRoundedIcon from "@mui/icons-material/FilterAltRounded";
import TitleRoundedIcon from "@mui/icons-material/TitleRounded";
import { glass, OVERLAY_GAP, TOOLBAR_WIDTH } from "./map-config";

export type PanelKey = "layers" | "legend" | "filters" | "header";

function ToolButton({
  title,
  onClick,
  active,
  disabled,
  children,
}: {
  title: string;
  onClick: () => void;
  active?: boolean;
  disabled?: boolean;
  children: React.ReactNode;
}) {
  return (
    <Tooltip title={title} placement="left">
      <span>
        <IconButton
          aria-label={title}
          aria-pressed={active}
          onClick={onClick}
          disabled={disabled}
          size="small"
          sx={(theme) => ({
            width: 34,
            height: 34,
            borderRadius: 1.5,
            color: active ? "primary.main" : "text.secondary",
            bgcolor: active ? alpha(theme.palette.primary.main, 0.14) : "transparent",
            "&:hover": {
              color: active ? "primary.main" : "text.primary",
              bgcolor: active ? alpha(theme.palette.primary.main, 0.22) : alpha(theme.palette.text.primary, 0.08),
            },
          })}
        >
          {children}
        </IconButton>
      </span>
    </Tooltip>
  );
}

/** Vertical toolbar floating at the map's top right. */
export function MapToolbar({
  onZoomIn,
  onZoomOut,
  onLocate,
  locating,
  open,
  onToggle,
}: {
  onZoomIn: () => void;
  onZoomOut: () => void;
  onLocate: () => void;
  locating: boolean;
  open: Record<PanelKey, boolean>;
  onToggle: (panel: PanelKey) => void;
}) {
  return (
    <Box
      role="toolbar"
      aria-orientation="vertical"
      aria-label="Map tools"
      sx={[
        glass,
        {
          position: "absolute",
          top: OVERLAY_GAP,
          right: OVERLAY_GAP,
          zIndex: 1000,
          width: TOOLBAR_WIDTH,
          p: "4px",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: "2px",
        },
      ]}
    >
      <ToolButton title="Zoom in" onClick={onZoomIn}>
        <AddRoundedIcon fontSize="small" />
      </ToolButton>
      <ToolButton title="Zoom out" onClick={onZoomOut}>
        <RemoveRoundedIcon fontSize="small" />
      </ToolButton>
      <ToolButton title="My location" onClick={onLocate} disabled={locating}>
        {locating ? <CircularProgress size={16} /> : <MyLocationRoundedIcon fontSize="small" />}
      </ToolButton>
      <Divider flexItem sx={{ my: 0.5 }} />
      <ToolButton title="Layers" onClick={() => onToggle("layers")} active={open.layers}>
        <LayersRoundedIcon fontSize="small" />
      </ToolButton>
      <ToolButton title="Legend" onClick={() => onToggle("legend")} active={open.legend}>
        <FormatListBulletedRoundedIcon fontSize="small" />
      </ToolButton>
      <ToolButton title="Filters" onClick={() => onToggle("filters")} active={open.filters}>
        <FilterAltRoundedIcon fontSize="small" />
      </ToolButton>
      <ToolButton title="Map header" onClick={() => onToggle("header")} active={open.header}>
        <TitleRoundedIcon fontSize="small" />
      </ToolButton>
    </Box>
  );
}
