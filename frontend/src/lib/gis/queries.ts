"use client";

import { useQuery } from "@tanstack/react-query";
import type { FeatureCollection, Point } from "geojson";
import { apiGet } from "@/lib/api-client";
import { qk } from "@/lib/query/keys";
import { DATA_LOG_GEOJSON_PATH, type DataLogPointProps } from "@/components/gis/map-config";

export type DataLogCollection = FeatureCollection<Point, DataLogPointProps>;

/**
 * Data-log submission points as GeoJSON, via the BFF (which adds the user's token), cached
 * by filter query. Collections are large and only change when the Kobo pipeline runs, so
 * they stay fresh for 5 minutes and are kept for 10 after the map stops using them. Several
 * components can read the same entry with their own `select` (e.g. the filter options and the
 * cluster layer both use the unfiltered collection).
 */
export function useDataLogGeoJson<R = DataLogCollection>(
  query: string,
  opts: { select?: (data: DataLogCollection) => R; enabled?: boolean } = {},
) {
  return useQuery({
    queryKey: qk.gis.dataLogs(query),
    queryFn: ({ signal }) =>
      apiGet<DataLogCollection>(`${DATA_LOG_GEOJSON_PATH}${query ? `?${query}` : ""}`, { signal }),
    staleTime: 5 * 60_000,
    gcTime: 10 * 60_000,
    ...opts,
  });
}
