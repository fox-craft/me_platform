import { NextResponse, type NextRequest } from "next/server";
import { adminAreas, GeoNamesError } from "@/lib/geo/geonames";

/**
 * The second-level administrative areas inside an admin 1 area:
 * GET /api/geo/admin2?country=NG&admin1=32 → [{ name, code }] (`admin1` is the code /api/geo/admin1 gave).
 */
export async function GET(request: NextRequest) {
  const country = request.nextUrl.searchParams.get("country")?.toUpperCase() ?? "";
  const admin1 = request.nextUrl.searchParams.get("admin1") ?? "";
  if (!/^[A-Z]{2}$/.test(country) || !/^[A-Za-z0-9]{1,20}$/.test(admin1)) {
    return NextResponse.json({ message: "country (ISO alpha-2) and admin1 (its code) are required" }, { status: 400 });
  }
  try {
    return NextResponse.json(await adminAreas(country, admin1));
  } catch (e) {
    return NextResponse.json({ message: e instanceof GeoNamesError ? e.message : "Lookup failed" }, { status: 502 });
  }
}
