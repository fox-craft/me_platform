"use client";

import { YearValue } from "@/lib/mocks/kpi-fixtures";


/** Tiny inline trend line for table rows — deliberately dependency-free. */
export function Sparkline({
    data,
    width = 92,
    height = 28,
    color = "currentColor",
}: {
    data: YearValue[];
    width?: number;
    height?: number;
    color?: string;
}) {
    if (!data || data.length < 2) return null;

    const values = data.map((d) => d.value);
    const min = Math.min(...values);
    const max = Math.max(...values);
    const range = max - min || 1;
    const stepX = width / (values.length - 1);
    const pad = 3;

    const points = values.map((v, i) => {
        const x = i * stepX;
        const y = pad + (height - pad * 2) - ((v - min) / range) * (height - pad * 2);
        return `${x},${y}`;
    });

    const [lastX, lastY] = points[points.length - 1].split(",").map(Number);

    return (
        <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{ display: "block" }} aria-hidden>
            <polyline
                points={points.join(" ")}
                fill="none"
                stroke={color}
                strokeWidth={1.75}
                strokeLinecap="round"
                strokeLinejoin="round"
            />
            <circle cx={lastX} cy={lastY} r={2.5} fill={color} />
        </svg>
    );
}