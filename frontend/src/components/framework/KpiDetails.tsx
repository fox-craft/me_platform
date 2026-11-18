"use client";

import { Chip, Stack } from "@mui/material";
import { StatusChip } from "@/components/common/StatusChip";
import { DetailFacts } from "./DetailFacts";
import { KPI_STATUS_LABELS, type KpiDetail } from "@/types/dashboard";
import { AGGREGATION_LABELS, type Kpi } from "@/types/framework";

/** A KPI's details under the page header: code, category, institution status, aggregation, unit and flags. */
export function KpiDetails({ detail, kpi }: { detail: KpiDetail; kpi?: Kpi }) {
  return (
    <DetailFacts
      chips={
        <Stack direction="row" spacing={1} sx={{ alignItems: "center", flexWrap: "wrap", rowGap: 0.5 }}>
          <Chip size="small" label={detail.kpiCode} />
          {detail.category && <Chip size="small" variant="outlined" label={detail.category} />}
          <StatusChip status={KPI_STATUS_LABELS[detail.institution.status]} />
          {kpi?.donorRelevant && <Chip size="small" label="Donor relevant" variant="outlined" />}
          {kpi?.sensitive && <Chip size="small" label="Sensitive" color="warning" variant="outlined" />}
        </Stack>
      }
      facts={[
        ["Aggregation", AGGREGATION_LABELS[detail.aggregationMethod]],
        ["Unit", detail.unit],
        ["Source", kpi?.sourceEntityName],
      ]}
    />
  );
}
