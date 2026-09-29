"use client";

import { YearValue } from "@/lib/mocks/kpi-fixtures";
import { Box, useTheme } from "@mui/material";

/**
 * Trend-over-time chart with an optional dashed target line, matching the
 * "KPI 6 — Delivery partners trained, 2020–2024" chart in the mockups.
 * Plain inline SVG — no charting library dependency required.
 */
export function KpiTrendChart({
    data,
    target,
    height = 220,
    isPercent = false,
}: {
    data: YearValue[];
    target?: number;
    height?: number;
    isPercent?: boolean;
}) {
    const theme = useTheme();
    const width = 720;
    const padding = { top: 28, right: 20, bottom: 28, left: 46 };

    if (!data || data.length < 2) return null;

    const allValues = data.map((d) => d.value).concat(target ? [target] : []);
    const maxVal = Math.max(...allValues) * 1.18;
    const plotW = width - padding.left - padding.right;
    const plotH = height - padding.top - padding.bottom;
    const stepX = data.length > 1 ? plotW / (data.length - 1) : 0;

    const yFor = (v: number) => padding.top + plotH - (v / maxVal) * plotH;
    const xFor = (i: number) => padding.left + i * stepX;

    const linePoints = data.map((d, i) => `${xFor(i)},${yFor(d.value)}`).join(" ");
    const targetY = target ? yFor(target) : null;
    const fmt = (v: number) => (isPercent ? `${v}%` : v.toLocaleString());

    return (
        <Box sx={{ width: "100%", overflowX: "auto" }}>
            <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height, display: "block" }}>
                {/* axes */}
                <line x1={padding.left} y1={padding.top} x2={padding.left} y2={height - padding.bottom} stroke={theme.palette.divider} />
                <line x1={padding.left} y1={height - padding.bottom} x2={width - padding.right} y2={height - padding.bottom} stroke={theme.palette.divider} />

                {targetY !== null && (
                    <>
                        <line
                            x1={padding.left}
                            y1={targetY}
                            x2={width - padding.right}
                            y2={targetY}
                            stroke={theme.palette.text.disabled}
                            strokeDasharray="5 4"
                            strokeWidth={1.25}
                        />
                        <text x={padding.left} y={targetY - 7} fontSize={11} fill={theme.palette.text.disabled}>
                            target {fmt(target!)}
                        </text>
                    </>
                )}

                <polyline points={linePoints} fill="none" stroke={theme.palette.statusOnTrack.dark} strokeWidth={2.5} />

                {data.map((d, i) => (
                    <g key={d.year}>
                        <circle cx={xFor(i)} cy={yFor(d.value)} r={4} fill={theme.palette.statusOnTrack.dark} />
                        {(i === 0 || i === data.length - 1) && (
                            <text
                                x={xFor(i)}
                                y={yFor(d.value) - 12}
                                fontSize={12}
                                fontWeight={700}
                                textAnchor={i === 0 ? "start" : "end"}
                                fill={theme.palette.text.primary}
                            >
                                {fmt(d.value)}
                            </text>
                        )}
                        <text x={xFor(i)} y={height - padding.bottom + 18} fontSize={11} textAnchor="middle" fill={theme.palette.text.secondary}>
                            {d.year}
                        </text>
                    </g>
                ))}
            </svg>
        </Box>
    );
}