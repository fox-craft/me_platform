"use client";

import { keepPreviousData, useQuery } from "@tanstack/react-query";
import { apiGet, apiMutate, query } from "@/lib/api-client";
import { filterQuery } from "@/lib/dashboard/api";
import { qk } from "@/lib/query/keys";
import { useApiMutation } from "@/lib/query/mutation";
import type { DataLogSummary, KpiOutcomeRow, OutcomeFilter, OutcomeStatus } from "@/types/dashboard";
import type { Page } from "@/types/iam";

export interface SortState {
  /** Spring property path, e.g. "period.year" */
  field: string;
  dir: "asc" | "desc";
}

const sortParam = (sort: SortState) => `${sort.field},${sort.dir}`;

/** One page of the raw outcomes (GET /v2/outcomes), filtered, paged and sorted by Spring. */
export function useOutcomes(filter: OutcomeFilter, page: number, size: number, sort: SortState) {
  return useQuery({
    queryKey: qk.outcomes.list(filter, page, size, sortParam(sort)),
    queryFn: () =>
      apiGet<Page<KpiOutcomeRow>>(
        `/v2/outcomes${filterQuery(filter, { page: String(page), size: String(size), sort: sortParam(sort) })}`,
      ),
    placeholderData: keepPreviousData,
  });
}

export function useOutcome(id: string | null) {
  return useQuery({
    queryKey: qk.outcomes.detail(id ?? ""),
    queryFn: () => apiGet<KpiOutcomeRow>(`/v2/outcomes/${id}`),
    enabled: !!id,
  });
}

const WORDING: Record<string, string> = { VERIFIED: "approved", FLAGGED: "flagged" };

/** Approves (VERIFIED) or flags outcomes: POST /v2/outcomes/verify with the status and the ids. */
export function useReviewOutcomes() {
  return useApiMutation({
    mutationFn: ({ ids, status }: { ids: string[]; status: Extract<OutcomeStatus, "VERIFIED" | "FLAGGED"> }) =>
      apiMutate<KpiOutcomeRow[]>("POST", "/v2/outcomes/verify", { ids, status }),
    invalidate: [qk.outcomes.all, qk.dashboard.all],
    success: (_, { ids, status }) => `${ids.length} outcome${ids.length === 1 ? "" : "s"} ${WORDING[status]}`,
  });
}

/** Rejects outcomes (soft delete). */
export function useRejectOutcomes() {
  return useApiMutation({
    mutationFn: (ids: string[]) => apiMutate<void>("DELETE", "/v2/outcomes", ids),
    invalidate: [qk.outcomes.all, qk.dashboard.all],
    success: (_, ids) => `${ids.length} outcome${ids.length === 1 ? "" : "s"} rejected`,
  });
}

/** One page of the data logs (dumps), newest sync first by default. */
export function useDataLogs(page: number, size: number, sort: SortState) {
  return useQuery({
    queryKey: qk.dataLogs.list(page, size, sortParam(sort)),
    queryFn: () =>
      apiGet<Page<DataLogSummary>>(`/v2/data-logs${query({ page, size, sort: sortParam(sort) })}`),
    placeholderData: keepPreviousData,
  });
}

/** A page of a dump's submissions; with `outcomeId` only those the outcome was computed from. */
export function useSubmissions(logId: string | null, outcomeId: string | null, page: number, size: number) {
  return useQuery({
    queryKey: qk.dataLogs.submissions(logId ?? "", outcomeId, page, size),
    queryFn: () =>
      apiGet<Page<Record<string, unknown>>>(
        `/v2/data-logs/${logId}/submissions${query({ outcomeId, page, size })}`,
      ),
    enabled: !!logId,
    placeholderData: keepPreviousData,
  });
}
