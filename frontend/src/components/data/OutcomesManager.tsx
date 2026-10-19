"use client";

import * as React from "react";
import { IconButton, Stack, ToggleButton, ToggleButtonGroup, Tooltip } from "@mui/material";
import FactCheckRoundedIcon from "@mui/icons-material/FactCheckRounded";
import { PageHeader } from "@/components/common/PageHeader";
import { FilterBar } from "@/components/filters/FilterBar";
import { OutcomeDrawer } from "./OutcomeDrawer";
import { OutcomeReviewActions } from "./OutcomeReviewActions";
import { OUTCOME_STATUS_LABELS } from "./outcome-status";
import { OutcomesTable } from "./OutcomesTable";
import { useDashboardFilters } from "@/lib/dashboard/filters";
import type { OutcomeStatus } from "@/types/dashboard";

const STATUSES: OutcomeStatus[] = ["UNVERIFIED", "FLAGGED", "VERIFIED"];

/**
 * Admin side of the outcomes: review (approve for the dashboards, flag, reject) one row at a
 * time, from the review drawer, or for the selected rows at once. The status toggles drive the
 * shared dashboard filters' status, so the filter chips and drawer stay in step.
 */
export function OutcomesManager() {
  const { filters, update } = useDashboardFilters();
  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [openId, setOpenId] = React.useState<string | null>(null);

  return (
    <>
      <PageHeader
        title="Outcomes"
        description="Review the outcomes extracted from the data sources: approve them for the dashboards, flag or reject them."
        action={
          <OutcomeReviewActions
            ids={[...selected]}
            variant="buttons"
            onDone={() => setSelected(new Set())}
          />
        }
      />
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={1.5}
        sx={{ mb: 2, justifyContent: "space-between", alignItems: { md: "center" } }}
      >
        <ToggleButtonGroup
          size="small"
          value={filters.status}
          onChange={(_, status: OutcomeStatus[]) => update({ status })}
          aria-label="Filter outcomes by status"
        >
          {STATUSES.map((status) => (
            <ToggleButton key={status} value={status} sx={{ px: 2, textTransform: "none" }}>
              {OUTCOME_STATUS_LABELS[status]}
            </ToggleButton>
          ))}
        </ToggleButtonGroup>
        <FilterBar />
      </Stack>
      <OutcomesTable
        selection={{ selected, onChange: setSelected }}
        actions={(row) => (
          <>
            <Tooltip title="Review">
              <IconButton size="small" onClick={() => setOpenId(row.id)}>
                <FactCheckRoundedIcon fontSize="small" />
              </IconButton>
            </Tooltip>
            <OutcomeReviewActions
              ids={[row.id]}
              status={row.status}
              variant="icons"
              onDone={() =>
                setSelected((prev) => {
                  const next = new Set(prev);
                  next.delete(row.id);
                  return next;
                })
              }
            />
          </>
        )}
      />
      <OutcomeDrawer outcomeId={openId} onClose={() => setOpenId(null)} />
    </>
  );
}
