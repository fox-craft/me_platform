"use client";

import { useState } from "react";
import { Box, ButtonBase, Collapse, Stack, Typography } from "@mui/material";
import ExpandLessRoundedIcon from "@mui/icons-material/ExpandLessRounded";
import ExpandMoreRoundedIcon from "@mui/icons-material/ExpandMoreRounded";
import { glass, OVERLAY_GAP, TOOLBAR_WIDTH } from "./map-config";

export interface LegendItem {
  label: string;
  color: string;
  count?: number;
}

export interface LegendSection {
  id: string;
  title: string;
  subtitle?: string;
  /** "point": dots; "cluster": adds a cluster-bubble explainer above the items */
  kind: "point" | "cluster";
  items: LegendItem[];
  /** Shown instead of the items when there are none. */
  empty?: string;
}

function ClusterExplainer() {
  return (
    <Stack direction="row" spacing={1} sx={{ alignItems: "center", mb: 0.75 }}>
      <Box
        sx={{
          width: 26,
          height: 26,
          flexShrink: 0,
          borderRadius: "50%",
          background: "conic-gradient(#f26522 0 200deg, #1f77b4 200deg 300deg, #2ca02c 300deg 360deg)",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <Box
          sx={{
            width: 18,
            height: 18,
            borderRadius: "50%",
            bgcolor: "rgba(7,22,42,.85)",
            color: "#fff",
            fontSize: 9,
            fontWeight: 700,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          n
        </Box>
      </Box>
      <Typography variant="caption" color="text.secondary" sx={{ lineHeight: 1.3 }}>
        Submissions in the cluster; the ring shows the program mix. Click to zoom in.
      </Typography>
    </Stack>
  );
}

/**
 * Legend floating at the bottom right, left of the toolbar column. The header stays
 * at the bottom and the body expands upward, one section per visible layer.
 */
export function MapLegend({ sections }: { sections: LegendSection[] }) {
  const [expanded, setExpanded] = useState(true);

  return (
    <Box
      sx={[
        glass,
        {
          position: "absolute",
          bottom: OVERLAY_GAP + 18, // clear of the attribution strip
          right: TOOLBAR_WIDTH + OVERLAY_GAP * 2,
          zIndex: 1000,
          width: 240,
          maxWidth: `calc(100% - ${TOOLBAR_WIDTH + OVERLAY_GAP * 3}px)`,
          maxHeight: "55%",
          display: "flex",
          flexDirection: "column",
          overflow: "hidden",
        },
      ]}
    >
      <Collapse in={expanded} sx={{ minHeight: 0, overflowY: "auto" }}>
        <Box sx={{ px: 1.5, pt: 1.25 }}>
          {sections.length === 0 && (
            <Typography variant="caption" color="text.secondary">
              No layers are switched on.
            </Typography>
          )}
          {sections.map((section) => (
            <Box key={section.id} sx={{ mb: 1.25 }}>
              <Typography variant="body2" sx={{ fontWeight: 700 }}>
                {section.title}
              </Typography>
              {section.subtitle && (
                <Typography variant="caption" color="text.secondary" sx={{ display: "block", mb: 0.75 }}>
                  {section.subtitle}
                </Typography>
              )}
              {section.kind === "cluster" && <ClusterExplainer />}
              {section.items.length === 0 && section.empty && (
                <Typography variant="caption" color="text.secondary">
                  {section.empty}
                </Typography>
              )}
              <Stack spacing={0.5}>
                {section.items.map((item) => (
                  <Stack key={item.label} direction="row" spacing={1} sx={{ alignItems: "center" }}>
                    <Box
                      sx={{
                        width: 12,
                        height: 12,
                        flexShrink: 0,
                        borderRadius: "50%",
                        bgcolor: item.color,
                        border: "1.5px solid #fff",
                        boxShadow: "0 0 0 1px rgba(0,0,0,.2)",
                      }}
                    />
                    <Typography variant="caption" noWrap sx={{ flex: 1, minWidth: 0 }}>
                      {item.label}
                    </Typography>
                    {item.count != null && (
                      <Typography variant="caption" color="text.secondary" className="tabular-nums">
                        {item.count.toLocaleString()}
                      </Typography>
                    )}
                  </Stack>
                ))}
              </Stack>
            </Box>
          ))}
        </Box>
      </Collapse>
      <ButtonBase
        onClick={() => setExpanded((e) => !e)}
        aria-expanded={expanded}
        sx={{
          px: 1.5,
          py: 0.75,
          justifyContent: "space-between",
          borderTop: expanded ? "1px solid" : "none",
          borderColor: "divider",
          flexShrink: 0,
        }}
      >
        <Typography variant="subtitle2">Legend</Typography>
        {expanded ? <ExpandMoreRoundedIcon fontSize="small" /> : <ExpandLessRoundedIcon fontSize="small" />}
      </ButtonBase>
    </Box>
  );
}
