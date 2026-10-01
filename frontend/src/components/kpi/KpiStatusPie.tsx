"use client";

import * as React from "react";
import { Box, Stack, Typography, useTheme } from "@mui/material";

export interface KpiStatusSplit {
  onTrack: number;
  atRisk: number;
  offTrack: number;
  noTarget: number;
}

const SIZE = 148;
const THICKNESS = 18;
/** Surface gap between segments, in px along the ring. */
const GAP = 2;

/**
 * How a program's or project's KPIs split by status, as a donut with the total in the middle.
 * The legend carries every count and share in text, so the split never depends on telling the
 * colours apart; segments keep a fixed order and are separated by a gap of the surface.
 */
export function KpiStatusPie({ counts }: { counts: KpiStatusSplit }) {
  const theme = useTheme();
  const [hovered, setHovered] = React.useState<string | null>(null);
  const segments = [
    { key: "onTrack", label: "On track", value: counts.onTrack, color: theme.palette.statusOnTrack.main },
    { key: "atRisk", label: "At risk", value: counts.atRisk, color: theme.palette.statusAtRisk.main },
    { key: "offTrack", label: "Off track", value: counts.offTrack, color: theme.palette.statusDelayed.main },
    { key: "noTarget", label: "No data or target", value: counts.noTarget, color: theme.palette.text.disabled },
  ];
  const total = segments.reduce((sum, s) => sum + s.value, 0);
  const share = (value: number) => (total ? Math.round((value / total) * 1000) / 10 : 0);

  const r = (SIZE - THICKNESS) / 2;
  const circumference = 2 * Math.PI * r;
  const drawn = segments.filter((s) => s.value > 0);
  const gap = drawn.length > 1 ? GAP : 0;
  const arcs = drawn.reduce<{ key: string; color: string; length: number; offset: number }[]>((list, s) => {
    const offset = list.length ? list[list.length - 1].offset + list[list.length - 1].length + gap : 0;
    return [...list, { key: s.key, color: s.color, length: (s.value / total) * circumference - gap, offset }];
  }, []);

  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={3} sx={{ alignItems: "center" }}>
      <Box sx={{ position: "relative", width: SIZE, height: SIZE, flexShrink: 0 }}>
        <svg
          width={SIZE}
          height={SIZE}
          viewBox={`0 0 ${SIZE} ${SIZE}`}
          role="img"
          aria-label={`KPI status: ${segments.map((s) => `${s.value} ${s.label.toLowerCase()}`).join(", ")}`}
        >
          <g transform={`rotate(-90 ${SIZE / 2} ${SIZE / 2})`} fill="none" strokeWidth={THICKNESS}>
            <circle cx={SIZE / 2} cy={SIZE / 2} r={r} stroke={theme.palette.action.hover} />
            {arcs.map((arc) => (
              <circle
                key={arc.key}
                cx={SIZE / 2}
                cy={SIZE / 2}
                r={r}
                stroke={arc.color}
                strokeDasharray={`${Math.max(arc.length, 0)} ${circumference}`}
                strokeDashoffset={-arc.offset}
                opacity={hovered && hovered !== arc.key ? 0.35 : 1}
                onMouseEnter={() => setHovered(arc.key)}
                onMouseLeave={() => setHovered(null)}
              />
            ))}
          </g>
        </svg>
        <Stack sx={{ position: "absolute", inset: 0, alignItems: "center", justifyContent: "center", pointerEvents: "none" }}>
          <Typography variant="h5" className="tabular-nums" sx={{ fontWeight: 700, lineHeight: 1 }}>
            {total}
          </Typography>
          <Typography variant="caption" color="text.secondary">
            KPIs
          </Typography>
        </Stack>
      </Box>

      <Stack spacing={0.75} sx={{ minWidth: 0, flex: 1 }}>
        {segments.map((s) => (
          <Stack
            key={s.key}
            direction="row"
            spacing={1}
            onMouseEnter={() => setHovered(s.key)}
            onMouseLeave={() => setHovered(null)}
            sx={{
              alignItems: "center",
              px: 0.75,
              borderRadius: 1,
              bgcolor: hovered === s.key ? "action.hover" : "transparent",
            }}
          >
            <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: s.color, flexShrink: 0 }} />
            <Typography variant="body2" sx={{ flex: 1 }}>
              {s.label}
            </Typography>
            <Typography variant="body2" className="tabular-nums" sx={{ fontWeight: 700 }}>
              {s.value}
            </Typography>
            <Typography
              variant="caption"
              color="text.secondary"
              className="tabular-nums"
              sx={{ width: 44, textAlign: "right" }}
            >
              {share(s.value)}%
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Stack>
  );
}
