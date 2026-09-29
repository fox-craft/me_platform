import { NextResponse, type NextRequest } from "next/server";
import { getToken } from "next-auth/jwt";
import { getMockApiResponse } from "@/lib/mocks/fixtures";
import { BACKEND_API_URL, USE_MOCKS } from "@/lib/backend/backend-client";

/**
 * Backend-for-Frontend proxy.
 *
 * Every data/analytics call the browser makes goes to
 * `/api/backend/<...path>` on this Next.js server, never directly to the
 * Spring Boot API. This route:
 *   1. Reads the signed-in user's session (server-side only — the access
 *      token never reaches client JavaScript).
 *   2. Forwards the request to `${BACKEND_API_URL}/<...path>` with a Bearer
 *      Authorization header, preserving method, query string and JSON body.
 *   3. Streams the backend's response (status + body) straight back, error
 *      bodies ({status, error, message}) included, so the UI can show them.
 *
 * A few legacy dashboard endpoints the backend doesn't serve yet (see
 * `getMockApiResponse`) are always answered from fixtures. With `USE_MOCKS=true`
 * (no backend) the session holds a mock token the backend would reject, so
 * backend calls are refused with 503 instead of being forwarded.
 */

async function handler(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  // `getToken` decodes the encrypted session cookie server-side, giving us
  // the raw backend access token without ever exposing it to the browser.
  const token = await getToken({ req: request, secret: process.env.AUTH_SECRET });

  if (!token) {
    return NextResponse.json({ message: "Not authenticated" }, { status: 401 });
  }
  if (token.error === "RefreshAccessTokenError") {
    return NextResponse.json({ message: "Session expired, please sign in again" }, { status: 401 });
  }

  const path = `/${(await params).path.join("/")}`;
  const search = request.nextUrl.search;

  const fixture = getMockApiResponse(path, request.method);
  if (fixture !== undefined) {
    return NextResponse.json(fixture);
  }
  if (USE_MOCKS) {
    return NextResponse.json(
      { message: `USE_MOCKS=true: ${request.method} ${path} needs the backend (set USE_MOCKS=false)` },
      { status: 503 }
    );
  }

  const init: RequestInit = {
    method: request.method,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token.accessToken}`,
    },
    cache: "no-store",
  };

  if (!["GET", "HEAD"].includes(request.method)) {
    const body = await request.text();
    if (body) init.body = body;
  }

  let backendRes: Response;
  try {
    backendRes = await fetch(`${BACKEND_API_URL}${path}${search}`, init);
  } catch {
    return NextResponse.json({ message: "The M&E API is not reachable" }, { status: 502 });
  }
  const contentType = backendRes.headers.get("content-type") ?? "";

  if (contentType.includes("application/json")) {
    const data = await backendRes.json().catch(() => null);
    return NextResponse.json(data, { status: backendRes.status });
  }

  // anything else (e.g. vector tiles) is streamed through untouched: reading it as text
  // would corrupt binary bodies
  const headers = new Headers();
  if (contentType) headers.set("Content-Type", contentType);
  const cacheControl = backendRes.headers.get("cache-control");
  if (cacheControl) headers.set("Cache-Control", cacheControl);
  const empty = backendRes.status === 204 || backendRes.status === 304;
  return new NextResponse(empty ? null : backendRes.body, { status: backendRes.status, headers });
}

export {
  handler as GET,
  handler as POST,
  handler as PUT,
  handler as PATCH,
  handler as DELETE,
};
