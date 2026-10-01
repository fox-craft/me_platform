"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import {
  Alert,
  Autocomplete,
  Box,
  Card,
  Chip,
  Grid,
  Skeleton,
  Stack,
  TextField,
  Typography,
} from "@mui/material";
import CompareArrowsRoundedIcon from "@mui/icons-material/CompareArrowsRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { StatusChip } from "@/components/common/StatusChip";
import { KpiStatusDots } from "@/components/kpi/KpiStatusDots";
import { StatStrip, type Stat } from "@/components/kpi/StatCard";
import { formatNumber, isPercentUnit } from "@/components/kpi/kpi-format";
import { CompareSection } from "./CompareSection";
import { useKpiDetail } from "@/lib/dashboard/queries";
import { useKpiOptions } from "@/lib/framework/queries";
import {
  KPI_STATUS_LABELS,
  type KpiDetail,
  type StatusCounts,
} from "@/types/dashboard";
import { AGGREGATION_LABELS, type Kpi } from "@/types/framework";

const PATH = "/dashboard/institutional-kpis/compare";

const standing = (c: StatusCounts) =>
  `${c.onTrack} on track · ${c.atRisk} at risk · ${c.offTrack} off track`;

/** The KPI picker: every KPI of the framework, grouped by category. */
function KpiSelect({
  kpis,
  value,
  loading,
  onChange,
}: {
  kpis: Kpi[];
  value: Kpi | null;
  loading: boolean;
  onChange: (kpi: Kpi | null) => void;
}) {
  const options = React.useMemo(
    () =>
      [...kpis].sort((a, b) =>
        (a.category ?? "").localeCompare(b.category ?? ""),
      ),
    [kpis],
  );
  return (
    <Autocomplete
      size="small"
      options={options}
      loading={loading}
      value={value}
      onChange={(_, kpi) => onChange(kpi)}
      groupBy={(k) => k.category?.trim() || "Other"}
      getOptionLabel={(k) => `${k.code} · ${k.name}`}
      getOptionKey={(k) => k.id}
      isOptionEqualToValue={(a, b) => a.id === b.id}
      renderInput={(params) => (
        <TextField {...params} label="KPI" placeholder="Select a KPI" />
      )}
      sx={{ width: { xs: "100%", md: 460 } }}
    />
  );
}

/** What the KPI is, and its figures from the institution down. */
export function KpiSummary({ detail }: { detail: KpiDetail }) {
  const i = detail.institution;
  const stats: Stat[] = [
    {
      label: "Institution",
      value: i.value != null ? formatNumber(i.value, detail.unit) : "—",
      caption:
        i.year != null
          ? `${isPercentUnit(detail.unit) ? "" : `${detail.unit ?? ""} · `}${i.year}`
          : "no data yet",
    },
    {
      label: "Target",
      value: i.target != null ? formatNumber(i.target, detail.unit) : "—",
      caption:
        i.progress != null
          ? `${i.progress.toFixed(0)}% of the way from baseline`
          : "no target for that year",
    },
    {
      label: "Programs reporting",
      value: detail.programCount,
      caption: standing(detail.programStatus),
    },
    {
      label: "Projects reporting",
      value: detail.projectCount,
      caption: standing(detail.projectStatus),
    },
    {
      label: "Outcome records",
      value: i.outcomeCount.toLocaleString(),
      caption: "at institution level, all years",
    },
  ];

  return (
    <Stack spacing={2}>
      <Card sx={{ p: { xs: 1.5, sm: 2.5 } }}>
        <Stack
          direction={{ xs: "column", md: "row" }}
          spacing={2}
          sx={{
            justifyContent: "space-between",
            alignItems: { md: "flex-start" },
          }}
        >
          <Stack spacing={0.75} sx={{ minWidth: 0 }}>
            <Stack
              direction="row"
              spacing={1}
              sx={{ alignItems: "center", flexWrap: "wrap", rowGap: 0.5 }}
            >
              <Chip size="small" label={detail.kpiCode} />
              {detail.category && (
                <Chip size="small" variant="outlined" label={detail.category} />
              )}
              <StatusChip status={KPI_STATUS_LABELS[i.status]} />
            </Stack>
            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              {detail.kpiName}
            </Typography>
            {detail.details && (
              <Typography variant="body2" color="text.secondary">
                {detail.details}
              </Typography>
            )}
            <Typography variant="caption" color="text.secondary">
              {AGGREGATION_LABELS[detail.aggregationMethod]}
              {detail.unit ? ` · ${detail.unit}` : ""}
            </Typography>
          </Stack>
          <Stack spacing={1} sx={{ flexShrink: 0 }}>
            {(
              [
                ["Programs", detail.programStatus],
                ["Projects", detail.projectStatus],
              ] as const
            ).map(([label, counts]) => (
              <Stack
                key={label}
                direction="row"
                spacing={1.5}
                sx={{ alignItems: "center", justifyContent: "space-between" }}
              >
                <Typography variant="caption" color="text.secondary">
                  {label}
                </Typography>
                <KpiStatusDots
                  onTrack={counts.onTrack}
                  atRisk={counts.atRisk}
                  offTrack={counts.offTrack}
                />
              </Stack>
            ))}
          </Stack>
        </Stack>
      </Card>
      <StatStrip stats={stats} />
      <Typography variant="caption" color="text.secondary">
        Institution → programs → projects: each level&apos;s figure is computed
        from its own outcomes, on its latest year with data, so a level is never
        the sum of the one below.
      </Typography>
    </Stack>
  );
}

/**
 * Compare tool for one KPI: its details and figures from the institution down, then two programs
 * or two projects reporting it side by side. The KPI comes from `?kpiId=`; picking another one
 * updates the address, so the page can be linked to and reloaded.
 */
export function KpiCompare({ kpiId }: { kpiId: string | null }) {
  const router = useRouter();
  const kpis = useKpiOptions<Kpi[]>({ select: (all) => all });
  const detail = useKpiDetail(kpiId);
  const selected = (kpis.data ?? []).find((k) => k.id === kpiId) ?? null;
  const select = (kpi: Kpi | null) =>
    router.replace(kpi ? `${PATH}?kpiId=${kpi.id}` : PATH, { scroll: false });

  return (
    <Stack spacing={3}>
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={2}
        sx={{ justifyContent: "space-between", alignItems: { md: "flex-end" } }}
      >
        <PageHeader
          title="Compare"
          description="One KPI across the programs and projects that report it."
        />
        {kpiId && (
          <Box sx={{ mb: 3 }}>
            <KpiSelect
              kpis={kpis.data ?? []}
              value={selected}
              loading={kpis.isLoading}
              onChange={select}
            />
          </Box>
        )}
      </Stack>

      {kpis.error && (
        <Alert severity="error">
          Could not load the KPIs: {kpis.error.message}
        </Alert>
      )}

      {!kpiId && (
        <Card sx={{ p: { xs: 3, sm: 5 } }}>
          <Stack
            spacing={2.5}
            sx={{
              alignItems: "center",
              textAlign: "center",
              maxWidth: 560,
              mx: "auto",
            }}
          >
            <CompareArrowsRoundedIcon color="primary" sx={{ fontSize: 44 }} />
            <Typography variant="h6" sx={{ fontWeight: 700 }}>
              Select a KPI to compare
            </Typography>
            <Typography variant="body2" color="text.secondary">
              Pick a KPI to see its figures at institution level and how many
              programs and projects report it. You can then set two of those
              programs, or two of those projects, side by side.
            </Typography>
            <KpiSelect
              kpis={kpis.data ?? []}
              value={null}
              loading={kpis.isLoading}
              onChange={select}
            />
          </Stack>
        </Card>
      )}

      {kpiId && detail.error && (
        <Alert severity="error">
          Could not load this KPI: {detail.error.message}
        </Alert>
      )}
      {kpiId && detail.isLoading && (
        <Stack spacing={2}>
          <Skeleton variant="rounded" height={132} />
          <Grid container spacing={2}>
            {Array.from({ length: 4 }, (_, i) => (
              <Grid key={i} size={{ xs: 12, sm: 6, md: 3 }}>
                <Skeleton variant="rounded" height={110} />
              </Grid>
            ))}
          </Grid>
        </Stack>
      )}
      {kpiId && detail.data && (
        <>
          <KpiSummary detail={detail.data} />
          <CompareSection detail={detail.data} />
        </>
      )}
    </Stack>
  );
}
