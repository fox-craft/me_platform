"use client";

import { useQueries } from "@tanstack/react-query";
import { qk } from "@/lib/query/keys";

export interface GeoArea {
  name: string;
  code: string;
}

/** A failed or unconfigured lookup just offers nothing: the selectors still list the areas in the data. */
async function lookup(path: string, signal?: AbortSignal): Promise<GeoArea[]> {
  const res = await fetch(path, { signal });
  return res.ok ? res.json() : [];
}

/** The admin 1 areas of each country, by country code; cached per country. */
export function useAdmin1Areas(countryCodes: string[]) {
  return useQueries({
    queries: countryCodes.map((code) => ({
      queryKey: qk.geo.admin1(code),
      queryFn: ({ signal }: { signal: AbortSignal }) => lookup(`/api/geo/admin1?country=${code}`, signal),
      staleTime: Infinity,
    })),
    combine: (results) => ({
      byCountry: Object.fromEntries(countryCodes.map((code, i) => [code, results[i].data ?? []])) as Record<
        string,
        GeoArea[]
      >,
      loading: results.some((r) => r.isLoading),
    }),
  });
}

/** The admin 2 areas inside each admin 1 area (a country code and the admin 1's code), in the order given. */
export function useAdmin2Areas(parents: { country: string; admin1: string }[]) {
  return useQueries({
    queries: parents.map(({ country, admin1 }) => ({
      queryKey: qk.geo.admin2(country, admin1),
      queryFn: ({ signal }: { signal: AbortSignal }) =>
        lookup(`/api/geo/admin2?country=${country}&admin1=${encodeURIComponent(admin1)}`, signal),
      staleTime: Infinity,
    })),
    combine: (results) => ({
      areas: results.map((r) => r.data ?? []),
      loading: results.some((r) => r.isLoading),
    }),
  });
}
