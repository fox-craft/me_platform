import { Chip } from "@mui/material";

const STATUS_COLOR: Record<string, "statusOnTrack" | "statusAtRisk" | "statusDelayed" | "default"> = {
  "On track": "statusOnTrack",
  "At risk": "statusAtRisk",
  Delayed: "statusDelayed",
  "Off track": "statusDelayed",
  Completed: "default",
};

export function StatusChip({ status }: { status: string }) {
  const color = STATUS_COLOR[status] ?? "default";
  const statusStyles =
    color === "default"
      ? undefined
      : {
        bgcolor: `${color}.light`,
        color: `${color}.dark`,
      };

  return (
    <Chip
      label={status}
      size="small"
      sx={statusStyles}
    />
  );
}
