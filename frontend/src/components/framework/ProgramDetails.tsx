"use client";

import { Chip, Stack } from "@mui/material";
import { yearsLabel } from "@/components/kpi/kpi-format";
import { AdminAreasText } from "@/components/geo/AdminAreasField";
import { DetailFacts } from "./DetailFacts";
import { entityNames, useEntityTree } from "@/lib/iam/queries";
import { PROJECT_STATUS_LABELS, type Program } from "@/types/framework";

/** A program's details under the page header: code, status, owner, duration, manager and areas. */
export function ProgramDetails({ program: p }: { program: Program }) {
  const owners = useEntityTree({ select: entityNames });
  const owner = p.ownerEntityId ? owners.data?.[p.ownerEntityId] : null;

  return (
    <DetailFacts
      chips={
        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <Chip size="small" label={p.code} />
          {p.status && <Chip size="small" color="primary" variant="outlined" label={PROJECT_STATUS_LABELS[p.status]} />}
        </Stack>
      }
      facts={[
        ["Owner", owner],
        ["Duration", yearsLabel(p.startYear ?? p.endYear, p.endYear)],
        ["Program manager", p.manager?.name],
      ]}
    >
      <AdminAreasText areas={p.areas} max={8} />
    </DetailFacts>
  );
}
