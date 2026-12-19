"use client";

import { useQuery } from "@tanstack/react-query";
import type { FeatureCollection, Point } from "geojson";
import { apiGet } from "@/lib/api-client";
import { qk } from "@/lib/query/keys";
import { SUBMISSION_GEOJSON_PATH, type SubmissionPointProps } from "@/components/gis/map-config";

export type SubmissionCollection = FeatureCollection<Point, SubmissionPointProps>;

/**
 * Submission points as GeoJSON, via the BFF (which adds the user's token), cached by filter
 * query. Collections are large and only change when the Kobo pipeline runs, so they stay fresh
 * for 5 minutes and are kept for 10 after the map stops using them.
 */
export function useSubmissionGeoJson(query: string, opts: { enabled?: boolean } = {}) {
  return useQuery({
    queryKey: qk.gis.submissions(query),
    queryFn: ({ signal }) =>
      apiGet<SubmissionCollection>(`${SUBMISSION_GEOJSON_PATH}${query ? `?${query}` : ""}`, { signal }),
    staleTime: 5 * 60_000,
    gcTime: 10 * 60_000,
    ...opts,
  });
}

/** How many map submissions a program has under the filter; no program id: submissions with no program. */
export interface SubmissionProgramCount {
  programId: string | null;
  programCode: string | null;
  count: number;
}

/** The programs that actually have submissions on the map, with counts: the legend's entries. */
export function useSubmissionPrograms(query: string) {
  return useQuery({
    queryKey: qk.gis.programs(query),
    queryFn: ({ signal }) =>
      apiGet<SubmissionProgramCount[]>(`/v2/submissions/programs${query ? `?${query}` : ""}`, { signal }),
    staleTime: 5 * 60_000,
    gcTime: 10 * 60_000,
  });
}

interface Named {
  id: string;
  code: string;
  name: string;
}

/** GET /v2/data-logs/{datasetId}/submissions/{submissionId}: the point's row and its answers. */
export interface SubmissionDetail {
  id: string;
  datasetId: string;
  submissionId: string;
  submissionUuid: string | null;
  submissionTime: string | null;
  assetUid: string | null;
  project: Named | null;
  program: Named | null;
  kpi: Named | null;
  admin0En: string | null;
  region: string | null;
  admin1En: string | null;
  admin2En: string | null;
  longitude: number | null;
  latitude: number | null;
  /** Kobo's submission as stored: flattened question paths → answers */
  data: Record<string, unknown> | null;
}

/** The clicked point's detail (needs data:sensitive:view; the error says when it is refused). */
export function useSubmissionDetail(datasetId: string, submissionId: string) {
  return useQuery({
    queryKey: qk.gis.submission(datasetId, submissionId),
    queryFn: ({ signal }) =>
      apiGet<SubmissionDetail>(
        `/v2/data-logs/${datasetId}/submissions/${encodeURIComponent(submissionId)}`,
        { signal },
      ),
    staleTime: 5 * 60_000,
    retry: false,
  });
}
