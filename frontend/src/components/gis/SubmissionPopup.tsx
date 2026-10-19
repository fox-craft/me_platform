"use client";

import { Alert, Box, CircularProgress, Divider, Stack, Typography } from "@mui/material";
import { useSubmissionDetail } from "@/lib/gis/queries";
import { humanise } from "@/lib/dashboard/filter-fields";
import { usePermissions } from "@/lib/permissions";
import type { SubmissionPointProps } from "./map-config";

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <Stack direction="row" spacing={1.5} sx={{ justifyContent: "space-between" }}>
      <Typography variant="caption" color="text.secondary" sx={{ flexShrink: 0 }}>
        {label}
      </Typography>
      <Typography variant="caption" sx={{ fontWeight: 600, textAlign: "right", wordBreak: "break-word" }}>
        {value ?? "—"}
      </Typography>
    </Stack>
  );
}

/** "adm/adm_adm1" → "Adm adm1": the last path segment, readable. */
const questionLabel = (path: string) => humanise(path.split("/").pop() ?? path);

function answerText(value: unknown): string {
  return typeof value === "object" && value !== null ? JSON.stringify(value) : String(value);
}

/** The submission's answers, fetched on click (the map's points carry only where/when/which). */
function Answers({ datasetId, submissionId }: { datasetId: string; submissionId: string }) {
  // raw answers can carry names and identification numbers: not requested without the right to see them
  const { rawDataRestriction } = usePermissions();
  if (rawDataRestriction) {
    return (
      <Alert severity="info" sx={{ fontSize: 12, py: 0, "& .MuiAlert-message": { py: 0.75 } }}>
        {rawDataRestriction}
      </Alert>
    );
  }
  return <AnswersLoaded datasetId={datasetId} submissionId={submissionId} />;
}

function AnswersLoaded({ datasetId, submissionId }: { datasetId: string; submissionId: string }) {
  const detail = useSubmissionDetail(datasetId, submissionId);
  if (detail.isLoading) {
    return (
      <Stack direction="row" spacing={1} sx={{ alignItems: "center", py: 0.5 }}>
        <CircularProgress size={14} />
        <Typography variant="caption" color="text.secondary">
          Loading submission…
        </Typography>
      </Stack>
    );
  }
  if (detail.error) {
    return (
      <Typography variant="caption" color="text.secondary">
        {detail.error.message}
      </Typography>
    );
  }
  // Kobo's own fields (_id, _geolocation, …) are bookkeeping; the survey's answers are the rest
  const answers = Object.entries(detail.data?.data ?? {}).filter(([key, v]) => !key.startsWith("_") && v !== "" && v != null);
  return (
    <Stack spacing={0.5}>
      <Typography variant="overline" color="text.secondary" sx={{ lineHeight: 1.5 }}>
        Answers
      </Typography>
      {answers.length === 0 ? (
        <Typography variant="caption" color="text.secondary">
          No answers recorded.
        </Typography>
      ) : (
        <Stack spacing={0.5} sx={{ maxHeight: 200, overflowY: "auto", pr: 0.5 }}>
          {answers.map(([key, value]) => (
            <Row key={key} label={questionLabel(key)} value={answerText(value)} />
          ))}
        </Stack>
      )}
    </Stack>
  );
}

/** Popup body for a clicked submission point (same for tiles and clusters). */
export function SubmissionPopup({ props, color }: { props: SubmissionPointProps; color: string }) {
  const area = [props.admin2En, props.admin1En, props.admin0En].filter(Boolean).join(", ");

  return (
    <Box sx={{ minWidth: 240, maxWidth: 320 }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "center", mb: 1 }}>
        <Box sx={{ width: 10, height: 10, borderRadius: "50%", bgcolor: color, flexShrink: 0 }} />
        <Typography variant="subtitle2" noWrap>
          {props.projectCode ?? "Unassigned project"}
        </Typography>
      </Stack>
      <Stack spacing={0.5}>
        <Row label="Program" value={props.programCode} />
        <Row label="KPI" value={props.kpiCode} />
        <Row label="Submission" value={props.submissionId} />
        <Row
          label="Submitted"
          value={props.submissionTime ? new Date(props.submissionTime).toLocaleString() : null}
        />
        <Row label="Location" value={area || null} />
        <Row label="Region" value={props.region} />
      </Stack>
      <Divider sx={{ my: 1 }} />
      <Answers datasetId={props.datasetId} submissionId={props.submissionId} />
    </Box>
  );
}
