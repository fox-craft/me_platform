"use client";

import * as React from "react";
import { Button, IconButton, Stack, Tooltip } from "@mui/material";
import CheckCircleOutlineRoundedIcon from "@mui/icons-material/CheckCircleOutlineRounded";
import DeleteOutlineRoundedIcon from "@mui/icons-material/DeleteOutlineRounded";
import OutlinedFlagRoundedIcon from "@mui/icons-material/OutlinedFlagRounded";
import { ConfirmDialog, type ConfirmOptions } from "@/components/common/ConfirmDialog";
import { useRejectOutcomes, useReviewOutcomes } from "@/lib/data/queries";
import { usePermissions } from "@/lib/permissions";
import type { OutcomeStatus } from "@/types/dashboard";

/**
 * Approve, flag and reject for some outcomes, as icons (a table row) or labelled buttons (the
 * page header's bulk actions, the review drawer). Only shown to users who may review. `status`
 * is the outcome's own when it is one, to disable the decision it already has.
 */
export function OutcomeReviewActions({
  ids,
  status,
  variant,
  onDone,
}: {
  ids: string[];
  status?: OutcomeStatus;
  variant: "icons" | "buttons";
  /** after an action went through (e.g. clear the selection, close the drawer) */
  onDone?: () => void;
}) {
  const { has } = usePermissions();
  const review = useReviewOutcomes();
  const reject = useRejectOutcomes();
  const [confirm, setConfirm] = React.useState<ConfirmOptions | null>(null);
  const canReview = has(["outcomes:validate", "outcomes:approve"]);
  const canReject = has(["outcomes:delete", "outcomes:validate", "outcomes:approve"]);
  const none = ids.length === 0;
  const suffix = variant === "buttons" && ids.length > 1 ? ` (${ids.length})` : "";

  function decide(next: "VERIFIED" | "FLAGGED") {
    review.mutate({ ids, status: next }, { onSuccess: () => onDone?.() });
  }

  function askReject() {
    setConfirm({
      title: ids.length === 1 ? "Reject this outcome?" : `Reject ${ids.length} outcomes?`,
      message: "Rejected outcomes are removed from the dashboards and this list (they are soft deleted).",
      confirmLabel: "Reject",
      destructive: true,
      onConfirm: () => reject.mutateAsync(ids).then(() => onDone?.()).catch(() => {}),
    });
  }

  if (!canReview && !canReject) return null;

  const items = [
    canReview && {
      key: "approve",
      label: "Approve",
      color: "success" as const,
      icon: <CheckCircleOutlineRoundedIcon fontSize="small" />,
      disabled: none || status === "VERIFIED" || review.isPending,
      onClick: () => decide("VERIFIED"),
    },
    canReview && {
      key: "flag",
      label: "Flag",
      color: "warning" as const,
      icon: <OutlinedFlagRoundedIcon fontSize="small" />,
      disabled: none || status === "FLAGGED" || review.isPending,
      onClick: () => decide("FLAGGED"),
    },
    canReject && {
      key: "reject",
      label: "Reject",
      color: "error" as const,
      icon: <DeleteOutlineRoundedIcon fontSize="small" />,
      disabled: none || reject.isPending,
      onClick: askReject,
    },
  ].filter((item) => item !== false);

  return (
    <>
      <Stack direction="row" spacing={variant === "icons" ? 0 : 1} sx={{ display: "inline-flex" }}>
        {items.map((item) =>
          variant === "icons" ? (
            <Tooltip key={item.key} title={item.label}>
              <span>
                <IconButton size="small" color={item.color} disabled={item.disabled} onClick={item.onClick}>
                  {item.icon}
                </IconButton>
              </span>
            </Tooltip>
          ) : (
            <Button
              key={item.key}
              size="small"
              variant="outlined"
              color={item.color}
              startIcon={item.icon}
              disabled={item.disabled}
              onClick={item.onClick}
            >
              {item.label}
              {suffix}
            </Button>
          ),
        )}
      </Stack>
      <ConfirmDialog options={confirm} onClose={() => setConfirm(null)} />
    </>
  );
}
