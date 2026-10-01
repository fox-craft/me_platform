"use client";

import * as React from "react";
import {
  Alert,
  Autocomplete,
  Card,
  Chip,
  FormControlLabel,
  Grid,
  Stack,
  Switch,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from "@mui/material";
import { StatusChip } from "@/components/common/StatusChip";
import { PerformanceCard } from "./PerformanceCard";
import { formatNumber } from "@/components/kpi/kpi-format";
import {
  KPI_STATUS_LABELS,
  type KpiDetail,
  type LevelPerformance,
} from "@/types/dashboard";

type Level = "programs" | "projects";

/** A project reporting the KPI under two programs has an entry for each, so the program is part of its key. */
const keyOf = (p: LevelPerformance) => `${p.id}:${p.programId ?? ""}`;
const labelOf = (p: LevelPerformance) =>
  `${p.code} · ${p.name}${p.programCode ? ` (${p.programCode})` : ""}`;

/** "A is 1,200 (35%) ahead of B", when both have a value. */
function difference(
  a: LevelPerformance,
  b: LevelPerformance,
  unit?: string | null,
): string | null {
  if (a.value == null || b.value == null) return null;
  const years =
    a.year === b.year ? `in ${a.year}` : `(${a.year} against ${b.year})`;
  if (a.value === b.value) return `A and B are level ${years}.`;
  const [ahead, behind] =
    a.value > b.value ? (["A", "B"] as const) : (["B", "A"] as const);
  const gap = Math.abs(a.value - b.value);
  const lower = Math.min(a.value, b.value);
  const share = lower > 0 ? ` (${Math.round((gap / lower) * 100)}%)` : "";
  return `${ahead} is ${formatNumber(gap, unit)}${share} ahead of ${behind} ${years}.`;
}

/** The two selectors and cards of one level. Keyed by KPI and level, so it starts from that level's first two. */
function ComparePair({ level, detail }: { level: Level; detail: KpiDetail }) {
  const entries = level === "programs" ? detail.programs : detail.projects;
  const [picks, setPicks] = React.useState<[string | null, string | null]>(
    () => [
      entries[0] ? keyOf(entries[0]) : null,
      entries[1] ? keyOf(entries[1]) : null,
    ],
  );
  const [showProjects, setShowProjects] = React.useState(false);
  const picked = picks.map(
    (key) => entries.find((e) => keyOf(e) === key) ?? null,
  );
  const [a, b] = picked;
  const what = level === "programs" ? "program" : "project";

  if (entries.length < 2) {
    return (
      <Alert severity="info">
        {entries.length === 0
          ? `No ${what} you can see reports this KPI yet.`
          : `Only one ${what} reports this KPI (${labelOf(entries[0])}), so there is nothing to compare it with.`}
      </Alert>
    );
  }

  const hrefOf = (p: LevelPerformance) =>
    level === "programs"
      ? `/dashboard/programs/${p.id}`
      : `/dashboard/programs/${p.programId}/${p.id}`;
  const summary = a && b ? difference(a, b, detail.unit) : null;

  return (
    <Stack spacing={2.5}>
      <Grid container spacing={2}>
        {(["A", "B"] as const).map((side, i) => (
          <Grid key={side} size={{ xs: 12, md: 6 }}>
            <Autocomplete
              size="small"
              options={entries.filter((e) => keyOf(e) !== picks[1 - i])}
              value={picked[i]}
              onChange={(_, next) =>
                setPicks((current) => {
                  const updated: [string | null, string | null] = [...current];
                  updated[i] = next ? keyOf(next) : null;
                  return updated;
                })
              }
              getOptionLabel={labelOf}
              getOptionKey={keyOf}
              isOptionEqualToValue={(x, y) => keyOf(x) === keyOf(y)}
              renderInput={(params) => (
                <TextField
                  {...params}
                  label={`${what.charAt(0).toUpperCase()}${what.slice(1)} ${side}`}
                  placeholder={`Select a ${what}`}
                />
              )}
            />
          </Grid>
        ))}
      </Grid>

      <Stack
        direction={{ xs: "column", sm: "row" }}
        spacing={1}
        sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}
      >
        <Typography variant="body2" sx={{ fontWeight: 600 }} aria-live="polite">
          {summary ??
            (a && b
              ? "One of the two has no data yet, so they can't be set against each other."
              : `Select two ${what}s to compare.`)}
        </Typography>
        {level === "programs" && (
          <FormControlLabel
            control={
              <Switch
                size="small"
                checked={showProjects}
                onChange={(e) => setShowProjects(e.target.checked)}
              />
            }
            label={
              <Typography variant="body2">
                Show contributing projects
              </Typography>
            }
            sx={{ mr: 0 }}
          />
        )}
      </Stack>

      <Grid container spacing={2}>
        {picked.map((p, i) => (
          <Grid key={i} size={{ xs: 12, md: 6 }}>
            {p ? (
              <PerformanceCard
                side={i === 0 ? "A" : "B"}
                performance={p}
                unit={detail.unit}
                href={hrefOf(p)}
              >
                {level === "programs" && showProjects && (
                  <ContributingProjects
                    projects={detail.projects.filter(
                      (x) => x.programId === p.id,
                    )}
                    unit={detail.unit}
                  />
                )}
              </PerformanceCard>
            ) : (
              <Card
                variant="outlined"
                sx={{
                  p: 3,
                  height: "100%",
                  minHeight: 160,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "center",
                }}
              >
                <Typography variant="body2" color="text.secondary">
                  Select {what} {i === 0 ? "A" : "B"} above.
                </Typography>
              </Card>
            )}
          </Grid>
        ))}
      </Grid>
    </Stack>
  );
}

/** The projects reporting the KPI under a program, with each one's own figure. */
function ContributingProjects({
  projects,
  unit,
}: {
  projects: LevelPerformance[];
  unit?: string | null;
}) {
  return (
    <Stack
      spacing={1}
      sx={{ pt: 1, borderTop: "1px solid", borderColor: "divider" }}
    >
      <Typography
        variant="overline"
        color="text.secondary"
        sx={{ lineHeight: 1.6 }}
      >
        Contributing projects ({projects.length})
      </Typography>
      {projects.length === 0 && (
        <Typography variant="body2" color="text.secondary">
          No project reports this KPI under the program.
        </Typography>
      )}
      {projects.map((p) => (
        <Stack
          key={keyOf(p)}
          direction="row"
          spacing={1.5}
          sx={{ alignItems: "center", justifyContent: "space-between" }}
        >
          <Stack sx={{ minWidth: 0 }}>
            <Typography variant="body2" noWrap title={p.name ?? ""}>
              {p.name}
            </Typography>
            <Typography variant="caption" color="text.secondary">
              {p.code}
              {p.year != null ? ` · ${p.year}` : ""}
            </Typography>
          </Stack>
          <Stack
            direction="row"
            spacing={1}
            sx={{ alignItems: "center", flexShrink: 0 }}
          >
            <Typography
              variant="body2"
              className="tabular-nums"
              sx={{ fontWeight: 700 }}
            >
              {p.value != null ? formatNumber(p.value, unit) : "—"}
            </Typography>
            <StatusChip status={KPI_STATUS_LABELS[p.status]} />
          </Stack>
        </Stack>
      ))}
      {projects.length > 0 && (
        <Typography variant="caption" color="text.secondary">
          The program&apos;s figure comes from its own outcomes; it is not the
          sum of these.
        </Typography>
      )}
    </Stack>
  );
}

/**
 * Compare two programs, or two projects, on the KPI: pick the level, then the two to set side by
 * side. Programs are only compared with programs and projects with projects.
 */
export function CompareSection({ detail }: { detail: KpiDetail }) {
  const [level, setLevel] = React.useState<Level>("programs");
  return (
    <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
      <Stack spacing={2.5}>
        <Stack
          direction={{ xs: "column", sm: "row" }}
          spacing={1.5}
          sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}
        >
          <Stack>
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              Compare
            </Typography>
            <Typography variant="caption" color="text.secondary">
              Two programs, or two projects, that report {detail.kpiCode}, side
              by side.
            </Typography>
          </Stack>
          <ToggleButtonGroup
            exclusive
            size="small"
            value={level}
            onChange={(_, next) => next && setLevel(next)}
          >
            <ToggleButton
              value="programs"
              sx={{ textTransform: "none", px: 2 }}
            >
              Programs{" "}
              <Chip
                size="small"
                label={detail.programs.length}
                sx={{ ml: 1, height: 20 }}
              />
            </ToggleButton>
            <ToggleButton
              value="projects"
              sx={{ textTransform: "none", px: 2 }}
            >
              Projects{" "}
              <Chip
                size="small"
                label={detail.projects.length}
                sx={{ ml: 1, height: 20 }}
              />
            </ToggleButton>
          </ToggleButtonGroup>
        </Stack>
        <ComparePair
          key={`${detail.kpiId}-${level}`}
          level={level}
          detail={detail}
        />
      </Stack>
    </Card>
  );
}
