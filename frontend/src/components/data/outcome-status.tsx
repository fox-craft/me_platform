import { Chip } from "@mui/material";
import type { OutcomeStatus } from "@/types/dashboard";

/** What the platform calls each outcome status: new from the pipeline, approved for the dashboards, flagged. */
export const OUTCOME_STATUS_LABELS: Record<OutcomeStatus, string> = {
  UNVERIFIED: "New",
  VERIFIED: "Approved",
  FLAGGED: "Flagged",
};

const COLORS: Record<OutcomeStatus, "default" | "success" | "warning"> = {
  UNVERIFIED: "default",
  VERIFIED: "success",
  FLAGGED: "warning",
};

export function OutcomeStatusChip({ status }: { status: OutcomeStatus }) {
  return <Chip size="small" color={COLORS[status]} variant={status === "UNVERIFIED" ? "outlined" : "filled"} label={OUTCOME_STATUS_LABELS[status]} />;
}
