/**
 * Client-side helper for calling the app's own BFF routes at
 * `/api/backend/*`. Components never talk to the Spring Boot API directly
 * and never see an access token — the proxy route attaches it server-side.
 */

/** A failed backend call; message is the backend's own (e.g. "Role already exists: X"). */
export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly code?: string,
    public readonly fields?: Record<string, string>
  ) {
    super(message);
  }
}

async function toError(res: Response, method: string, path: string): Promise<ApiError> {
  const body = await res.json().catch(() => null);
  const fields = body?.fields as Record<string, string> | undefined;
  const fieldText = fields ? `: ${Object.entries(fields).map(([k, v]) => `${k} ${v}`).join(", ")}` : "";
  const message =
    (typeof body?.message === "string" && body.message) ||
    (res.status === 403 ? "You don't have permission to do that." : `${method} ${path} failed with ${res.status}`);
  return new ApiError(res.status, message + fieldText, body?.error, fields);
}

/** `signal` lets TanStack Query cancel a request whose result is no longer needed. */
export async function apiGet<T>(path: string, init?: { signal?: AbortSignal }): Promise<T> {
  const res = await fetch(`/api/backend${path}`, { method: "GET", signal: init?.signal });
  if (!res.ok) throw await toError(res, "GET", path);
  return res.json();
}

export async function apiMutate<T>(
  method: "POST" | "PUT" | "PATCH" | "DELETE",
  path: string,
  body?: unknown
): Promise<T> {
  const res = await fetch(`/api/backend${path}`, {
    method,
    headers: body !== undefined ? { "Content-Type": "application/json" } : undefined,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw await toError(res, method, path);
  if (res.status === 204) return undefined as T;
  const text = await res.text();
  return (text ? JSON.parse(text) : undefined) as T;
}

/** Builds a query string, skipping empty values. */
export function query(params: Record<string, string | number | boolean | null | undefined>): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  });
  const s = search.toString();
  return s ? `?${s}` : "";
}
