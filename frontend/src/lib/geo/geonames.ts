/**
 * GeoNames lookups for the admin-area selectors. They run server-side so the GeoNames account
 * (GEONAMES_USERNAME) stays out of the browser, and are cached for a day. Without an account
 * configured every lookup answers [].
 */

export interface GeoArea {
  name: string;
  /** GeoNames' code of the area within its parent (adminCode1 / adminCode2) */
  code: string;
}

interface GeoNamesResult {
  geonames?: { name: string; adminCode1?: string; adminCode2?: string }[];
  status?: { message: string };
}

export class GeoNamesError extends Error {}

/** A country's admin 1 areas, or with `admin1Code` the admin 2 areas inside that one. */
export async function adminAreas(countryCode: string, admin1Code?: string): Promise<GeoArea[]> {
  const username = process.env.GEONAMES_USERNAME;
  if (!username) return [];
  const params = new URLSearchParams({
    country: countryCode,
    featureCode: admin1Code ? "ADM2" : "ADM1",
    maxRows: "1000",
    username,
  });
  if (admin1Code) params.set("adminCode1", admin1Code);

  let body: GeoNamesResult;
  try {
    const res = await fetch(`https://secure.geonames.org/searchJSON?${params}`, { next: { revalidate: 86400 } });
    body = (await res.json()) as GeoNamesResult;
  } catch {
    throw new GeoNamesError("GeoNames is unreachable");
  }
  if (!body.geonames) throw new GeoNamesError(body.status?.message ?? "GeoNames lookup failed");
  return body.geonames
    .map((g) => ({ name: g.name, code: (admin1Code ? g.adminCode2 : g.adminCode1) ?? "" }))
    .sort((a, b) => a.name.localeCompare(b.name));
}
