"use client";

import Link from "next/link";
import { Chip, Stack, Typography } from "@mui/material";
import { StatusChip } from "@/components/common/StatusChip";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { AdminAreasText } from "@/components/geo/AdminAreasField";
import { DetailFacts } from "./DetailFacts";
import { money } from "./shared";
import { useProjectSummaries } from "@/lib/dashboard/queries";
import { useProgramOptions } from "@/lib/framework/queries";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { KPI_STATUS_LABELS } from "@/types/dashboard";
import { PROJECT_STATUS_LABELS, type Project } from "@/types/framework";

/** A project's details under the page header: code, status, owner and partners, duration, budget, areas and programs. */
export function ProjectDetails({ project: p }: { project: Project }) {
  const owners = useEntityTree({ select: entityNames });
  // shares the cache entry of ProjectKpiStatusSection
  const summary = useProjectSummaries({ projectId: p.id }, { select: (list) => list[0] ?? null });
  const programs = useProgramOptions({
    select: (all) => Object.fromEntries(all.map((x) => [x.id, x])) as Record<string, { code: string; name: string }>,
  });
  const s = summary.data;
  const owner = p.ownerEntityId ? owners.data?.[p.ownerEntityId] : null;
  const partners = p.linkedEntityIds.map((id) => owners.data?.[id] ?? "partner").join(", ");

  return (
    <DetailFacts
      chips={
        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <Chip size="small" label={p.code} />
          {p.status && <Chip size="small" color="primary" variant="outlined" label={PROJECT_STATUS_LABELS[p.status]} />}
          {s && <StatusChip status={KPI_STATUS_LABELS[s.status]} />}
        </Stack>
      }
      facts={[
        ["Owner", owner],
        ["Partners", partners],
        ["Duration", yearsLabel(p.startYear ?? p.endYear, p.endYear)],
        ["Project manager", p.manager?.name],
        ["Total budget", p.budget != null ? money(p.budget, p.currency) : null],
      ]}
    >
      <AdminAreasText areas={p.areas} max={8} />
      {s && s.programIds.length > 0 && (
        <Stack direction="row" sx={{ alignItems: "center", flexWrap: "wrap", gap: 0.75 }}>
          <Typography variant="body2" color="text.secondary">
            Reports under:
          </Typography>
          {s.programIds.map((id) => (
            <Chip
              key={id}
              size="small"
              variant="outlined"
              label={programs.data?.[id] ? `${programs.data[id].code} · ${programs.data[id].name}` : "…"}
              component={Link}
              href={`/admin/framework/programs/${id}`}
              clickable
            />
          ))}
        </Stack>
      )}
    </DetailFacts>
  );
}
