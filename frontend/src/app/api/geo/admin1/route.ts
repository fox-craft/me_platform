import { NextResponse, type NextRequest } from "next/server";
import { adminAreas, GeoNamesError } from "@/lib/geo/geonames";

/** The first-level administrative areas of a country: GET /api/geo/admin1?country=NG → [{ name, code }]. */
export async function GET(request: NextRequest) {
  const country = request.nextUrl.searchParams.get("country")?.toUpperCase() ?? "";
  if (!/^[A-Z]{2}$/.test(country)) {
    return NextResponse.json({ message: "country must be an ISO alpha-2 code" }, { status: 400 });
  }
  try {
    return NextResponse.json(await adminAreas(country));
  } catch (e) {
    return NextResponse.json({ message: e instanceof GeoNamesError ? e.message : "Lookup failed" }, { status: 502 });
  }
}
