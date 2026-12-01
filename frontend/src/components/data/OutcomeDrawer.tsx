"use client";

import * as React from "react";
import {
  Alert,
  Box,
  Divider,
  Drawer,
  IconButton,
  LinearProgress,
  Stack,
  Typography,
} from "@mui/material";
import CloseRoundedIcon from "@mui/icons-material/CloseRounded";
import { CountryFlag } from "@/components/geo/CountryFlag";
import { formatNumber } from "@/components/kpi/kpi-format";
import { OutcomeReviewActions } from "./OutcomeReviewActions";
import { OutcomeStatusChip } from "./outcome-status";
import { SubmissionsTable } from "./SubmissionsTable";
import { useOutcome } from "@/lib/data/queries";
import { errorMessage } from "@/lib/notify";
import { usePermissions } from "@/lib/permissions";
import type { KpiOutcomeRow } from "@/types/dashboard";

const when = (date?: string | null) => (date ? new Date(date).toLocaleString() : null);

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Box sx={{ minWidth: 0 }}>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="body2" component="div" sx={{ fontWeight: 500 }}>
        {children ?? "—"}
      </Typography>
    </Box>
  );
}

function review(o: KpiOutcomeRow): string | null {
  if (o.status === "VERIFIED" && o.verifiedBy) return `Approved by ${o.verifiedBy}, ${when(o.verifiedDate)}`;
  if (o.status === "FLAGGED" && o.flaggedBy) return `Flagged by ${o.flaggedBy}, ${when(o.flaggedDate)}`;
  return null;
}

/**
 * One outcome in a side drawer: its details, the review actions, and the submissions of its
 * data log that the value was computed from.
 */
export function OutcomeDrawer({ outcomeId, onClose }: { outcomeId: string | null; onClose: () => void }) {
  const outcome = useOutcome(outcomeId);
  const { has, rawDataRestriction } = usePermissions();
  const o = outcome.data;

  return (
    <Drawer anchor="right" open={!!outcomeId} onClose={onClose} slotProps={{ paper: { sx: { width: { xs: "100%", md: 920 } } } }}>
      {outcome.isFetching && <LinearProgress />}
      <Stack spacing={2.5} sx={{ p: { xs: 2, sm: 3 } }}>
        <Stack direction="row" spacing={1} sx={{ alignItems: "flex-start", justifyContent: "space-between" }}>
          <Box sx={{ minWidth: 0 }}>
            <Typography variant="overline" color="text.secondary">
              Outcome review
            </Typography>
            <Typography variant="h6" sx={{ lineHeight: 1.25 }}>
              {o ? `${o.kpi.code} · ${o.kpi.name}` : "Loading…"}
            </Typography>
          </Box>
          <IconButton onClick={onClose} aria-label="Close">
            <CloseRoundedIcon />
          </IconButton>
        </Stack>

        {outcome.isError && <Alert severity="error">{errorMessage(outcome.error)}</Alert>}

        {o && (
          <>
            <Stack direction="row" spacing={1.5} sx={{ alignItems: "center", flexWrap: "wrap", rowGap: 1 }}>
              <OutcomeStatusChip status={o.status} />
              <Typography variant="caption" color="text.secondary">
                {review(o) ?? "Not reviewed yet"}
              </Typography>
              <Box sx={{ flex: 1 }} />
              <OutcomeReviewActions ids={[o.id]} status={o.status} variant="buttons" onDone={onClose} />
            </Stack>

            <Box
              sx={{
                display: "grid",
                gap: 2,
                gridTemplateColumns: { xs: "repeat(2, 1fr)", sm: "repeat(4, 1fr)" },
              }}
            >
              <Field label="Value">
                {formatNumber(o.value)}
                {o.pendingValue != null && (
                  <Typography variant="caption" color="warning.main" sx={{ display: "block" }}>
                    The data now gives {formatNumber(o.pendingValue)}. Reject this outcome to have the next pipeline run
                    write the new value for review.
                  </Typography>
                )}
              </Field>
              <Field label="Period">
                {[o.period.year, o.period.quarter, o.period.month ? `M${o.period.month}` : null].filter(Boolean).join(" ")}
              </Field>
              <Field label="Progress">{o.trend?.progress != null ? `${o.trend.progress.toFixed(1)}%` : null}</Field>
              <Field label="On track">{o.onTrack == null ? null : o.onTrack ? "Yes" : "No"}</Field>
              <Field label="Program">{o.program ? `${o.program.code} · ${o.program.name}` : null}</Field>
              <Field label="Project">{o.project ? `${o.project.code} · ${o.project.name}` : null}</Field>
              <Field label="Country">
                {o.admin?.admin0En ? (
                  <span style={{ display: "inline-flex", alignItems: "center", gap: 6 }}>
                    <CountryFlag country={o.admin.admin0En} width={16} />
                    {o.admin.admin0En}
                  </span>
                ) : null}
              </Field>
              <Field label="Region / area">
                {[o.admin?.region, o.admin?.admin1En].filter(Boolean).join(" · ") || null}
              </Field>
              <Field label="Disaggregate">
                {Object.entries(o.disaggregate ?? {}).map(([k, v]) => `${k}: ${v}`).join(", ") || "Total"}
              </Field>
            </Box>

            <Divider />
            <Typography variant="subtitle1" sx={{ fontWeight: 700 }}>
              Contributing submissions
            </Typography>
            {/* first the access check: aggregates-only roles get no datasetId from the API, which must not read as "entered manually" */}
            {rawDataRestriction ? (
              <Alert severity="info">{rawDataRestriction}</Alert>
            ) : !o.datasetId ? (
              <Alert severity="info">This outcome was entered manually, so it has no source data log.</Alert>
            ) : has("data:view") ? (
              <SubmissionsTable key={o.id} logId={o.datasetId} outcomeId={o.id} />
            ) : (
              <Alert severity="info">You don&apos;t have access to the raw submissions.</Alert>
            )}
          </>
        )}
      </Stack>
    </Drawer>
  );
}
