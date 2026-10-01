"use client";

import * as React from "react";
import {
  Alert,
  Button,
  Card,
  CardHeader,
  Chip,
  IconButton,
  LinearProgress,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Tooltip,
  Typography,
} from "@mui/material";
import AddRoundedIcon from "@mui/icons-material/AddRounded";
import EditRoundedIcon from "@mui/icons-material/EditRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { AdminAreasText } from "@/components/geo/AdminAreasField";
import { ActivityFormDialog } from "./ActivityFormDialog";
import { ProgressBar, money } from "./shared";
import { useActivities, useDeleteActivity } from "@/lib/framework/queries";
import { usePermissions } from "@/lib/permissions";
import { ACTIVITY_STATUS_LABELS, type Activity, type ActivityStatus } from "@/types/framework";

const STATUS_COLOR: Record<ActivityStatus, "default" | "info" | "warning" | "success"> = {
  PLANNED: "default",
  IN_PROGRESS: "info",
  ON_HOLD: "warning",
  COMPLETED: "success",
  CANCELLED: "default",
};

const formatDate = (d?: string | null) => (d ? new Date(`${d}T00:00:00`).toLocaleDateString() : "—");

/** An activity is late when its end date has passed and it isn't completed or cancelled. */
const withLateFlag = (list: Activity[]) => {
  const today = new Date().toISOString().slice(0, 10);
  return list.map((a) => ({
    ...a,
    late: !!a.endDate && a.endDate < today && a.status !== "COMPLETED" && a.status !== "CANCELLED",
  }));
};

/** A project's activities: schedule, budget, spend and % done, from which its progress is derived. */
export function ProjectActivitiesSection({ projectId, currency }: { projectId: string; currency?: string | null }) {
  const { has } = usePermissions();
  const canEdit = has(["projects:edit", "projects:edit:own"]);
  const activities = useActivities(projectId, { select: withLateFlag });
  const remove = useDeleteActivity();
  const [form, setForm] = React.useState<{ activity: Activity | null } | null>(null);
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);

  return (
    <Card>
      <CardHeader
        title="Activities"
        subheader="Progress and expenses per activity. Justified = budget × % done."
        slotProps={{ title: { variant: "h6" } }}
        action={
          canEdit && (
            <Button startIcon={<AddRoundedIcon />} onClick={() => setForm({ activity: null })}>
              Add activity
            </Button>
          )
        }
      />
      {activities.isFetching && <LinearProgress />}
      {activities.error && (
        <Alert severity="error" sx={{ mx: 2, mb: 2 }}>
          {activities.error.message}
        </Alert>
      )}
      <TableContainer>
        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>Activity</TableCell>
              <TableCell>Schedule</TableCell>
              <TableCell>Status</TableCell>
              <TableCell>Progress</TableCell>
              <TableCell align="right">Budget</TableCell>
              <TableCell align="right">Justified</TableCell>
              <TableCell align="right">Spent</TableCell>
              {canEdit && <TableCell align="right" />}
            </TableRow>
          </TableHead>
          <TableBody>
            {(activities.data ?? []).map((a) => (
              <TableRow key={a.id} hover sx={{ opacity: a.status === "CANCELLED" ? 0.55 : 1 }}>
                <TableCell sx={{ maxWidth: 300 }}>
                  <Typography variant="body2" sx={{ fontWeight: 600 }}>
                    {a.code ? `${a.code} · ` : ""}
                    {a.name}
                  </Typography>
                  {(a.lead || a.description) && (
                    <Typography variant="caption" color="text.secondary" noWrap sx={{ display: "block" }}>
                      {[a.lead, a.description].filter(Boolean).join(" · ")}
                    </Typography>
                  )}
                  {a.assignedStaff.length > 0 && (
                    <Typography
                      variant="caption"
                      color="text.secondary"
                      noWrap
                      sx={{ display: "block" }}
                      title={a.assignedStaff.map((u) => u.name).join(", ")}
                    >
                      Staff: {a.assignedStaff.map((u) => u.name).join(", ")}
                    </Typography>
                  )}
                  <AdminAreasText areas={a.areas} />
                </TableCell>
                <TableCell sx={{ whiteSpace: "nowrap" }}>
                  <Typography variant="caption">
                    {formatDate(a.startDate)} – {formatDate(a.endDate)}
                  </Typography>
                  {a.late && <Chip size="small" color="error" label="Late" sx={{ ml: 0.5 }} />}
                </TableCell>
                <TableCell>
                  <Chip size="small" color={STATUS_COLOR[a.status]} label={ACTIVITY_STATUS_LABELS[a.status]} />
                </TableCell>
                <TableCell>
                  <ProgressBar value={a.progress} width={120} />
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {money(a.budget, currency)}
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {money(a.earnedValue, currency)}
                </TableCell>
                <TableCell align="right" className="tabular-nums">
                  {a.costVariance != null && a.costVariance < 0 ? (
                    <Tooltip title={`${money(-a.costVariance, currency)} more than the progress justifies`}>
                      <Typography variant="body2" color="warning.main" component="span" sx={{ fontWeight: 600 }}>
                        {money(a.spent, currency)}
                      </Typography>
                    </Tooltip>
                  ) : (
                    money(a.spent, currency)
                  )}
                </TableCell>
                {canEdit && (
                  <TableCell align="right" sx={{ whiteSpace: "nowrap" }}>
                    <Tooltip title="Edit">
                      <IconButton size="small" onClick={() => setForm({ activity: a })}>
                        <EditRoundedIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                    <Tooltip title="Delete">
                      <IconButton
                        size="small"
                        onClick={() =>
                          setConfirm({
                            title: `Delete "${a.name}"?`,
                            message: "It no longer counts towards the project's progress and budget.",
                            confirmLabel: "Delete",
                            destructive: true,
                            onConfirm: () => remove.mutateAsync(a).catch(() => {}),
                          })
                        }
                      >
                        <DeleteOutlineRoundedIcon fontSize="small" />
                      </IconButton>
                    </Tooltip>
                  </TableCell>
                )}
              </TableRow>
            ))}
            {activities.data?.length === 0 && (
              <TableRow>
                <TableCell colSpan={8}>
                  <Typography variant="body2" color="text.secondary" sx={{ py: 2, textAlign: "center" }}>
                    No activities yet. Add the project&apos;s activities with their budgets to track its progress.
                  </Typography>
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </TableContainer>
      {form && (
        <ActivityFormDialog
          key={form.activity?.id ?? "new"}
          projectId={projectId}
          currency={currency}
          activity={form.activity}
          onClose={() => setForm(null)}
        />
      )}
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </Card>
  );
}
