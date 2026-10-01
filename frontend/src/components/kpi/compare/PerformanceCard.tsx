"use client";

import * as React from "react";
import NextLink from "next/link";
import {
  Box,
  Button,
  Card,
  Chip,
  Divider,
  Stack,
  Typography,
  useTheme,
} from "@mui/material";
import ArrowForwardRoundedIcon from "@mui/icons-material/ArrowForwardRounded";
import { StatusChip } from "@/components/common/StatusChip";
import { ProgressBar } from "@/components/framework/shared";
import { Sparkline } from "@/components/kpi/Sparkline";
import { formatNumber, isPercentUnit } from "@/components/kpi/kpi-format";
import { KPI_STATUS_LABELS, type LevelPerformance } from "@/types/dashboard";

/** The yearly values with outcomes, for the sparkline. */
export const yearlyValues = (p: LevelPerformance) =>
  p.points
    .filter((pt) => pt.value != null && pt.outcomeCount > 0)
    .map((pt) => ({ year: pt.year, value: pt.value! }));

function Row({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <Stack
      direction="row"
      sx={{ justifyContent: "space-between", alignItems: "center", gap: 2 }}
    >
      <Typography variant="body2" color="text.secondary">
        {label}
      </Typography>
      <Typography
        variant="body2"
        component="div"
        className="tabular-nums"
        sx={{ fontWeight: 600 }}
      >
        {children}
      </Typography>
    </Stack>
  );
}

/**
 * One side of a comparison: a program's or project's performance on the KPI in its latest year
 * with data. `children` holds what hangs under it (a program's contributing projects).
 */
export function PerformanceCard({
  side,
  performance,
  unit,
  href,
  children,
}: {
  /** "A" or "B", tying the card to its selector */
  side: string;
  performance: LevelPerformance;
  unit?: string | null;
  /** its own dashboard */
  href?: string;
  children?: React.ReactNode;
}) {
  const theme = useTheme();
  const p = performance;
  const signed = (v: number) => `${v > 0 ? "+" : ""}${v.toFixed(0)}%`;

  return (
    <Card sx={{ p: 2.5, height: "100%" }}>
      <Stack spacing={2}>
        <Stack
          direction="row"
          spacing={1.5}
          sx={{ alignItems: "flex-start", justifyContent: "space-between" }}
        >
          <Stack
            direction="row"
            spacing={1.5}
            sx={{ minWidth: 0, alignItems: "flex-start" }}
          >
            <Chip
              size="small"
              color="primary"
              label={side}
              sx={{ fontWeight: 700 }}
            />
            <Stack sx={{ minWidth: 0 }}>
              <Typography
                variant="subtitle1"
                sx={{ fontWeight: 700, lineHeight: 1.3 }}
              >
                {p.name}
              </Typography>
              <Typography variant="caption" color="text.secondary">
                {p.code}
                {p.programCode ? ` · under ${p.programCode}` : ""}
              </Typography>
            </Stack>
          </Stack>
          <StatusChip status={KPI_STATUS_LABELS[p.status]} />
        </Stack>

        <Stack
          direction="row"
          sx={{ justifyContent: "space-between", alignItems: "flex-end" }}
        >
          <Stack>
            <Typography
              variant="h4"
              className="tabular-nums"
              sx={{ fontWeight: 700, lineHeight: 1.1 }}
            >
              {p.value != null ? formatNumber(p.value, unit) : "—"}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {p.year != null
                ? `${isPercentUnit(unit) ? "" : `${unit ?? ""} · `}${p.year}`
                : "no data yet"}
            </Typography>
          </Stack>
          <Sparkline
            data={yearlyValues(p)}
            width={120}
            height={36}
            color={theme.palette.statusOnTrack.dark}
          />
        </Stack>

        <Divider />

        <Stack spacing={1}>
          <Row label="Target">
            {p.target != null ? formatNumber(p.target, unit) : "no target"}
          </Row>
          <Row label="Progress to target">
            {p.progress != null ? (
              <ProgressBar value={p.progress} width={150} />
            ) : (
              "—"
            )}
          </Row>
          <Row label="Against target">
            {p.variance != null ? signed(p.variance) : "—"}
          </Row>
          <Row label="Baseline">
            {p.baseline != null ? formatNumber(p.baseline, unit) : "—"}
          </Row>
          <Row label="Outcome records">{p.outcomeCount.toLocaleString()}</Row>
        </Stack>

        {href && (
          <Box>
            <Button
              size="small"
              component={NextLink}
              href={href}
              endIcon={<ArrowForwardRoundedIcon />}
            >
              Open its dashboard
            </Button>
          </Box>
        )}
        {children}
      </Stack>
    </Card>
  );
}
