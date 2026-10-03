import type { BackendUserProfile } from "@/types/index";
import type { User as BackendUser } from "@/types/iam";

/**
 * Seam between the Next.js server and the Spring Boot backend's identity endpoint
 * (`BACKEND_API_URL`, e.g. http://localhost:5000/meapi). Sign-in itself happens in Keycloak
 * (src/auth.ts); the backend turns the Keycloak access token into the user's platform profile.
 * With `USE_MOCKS=true` there is no backend: the demo profile comes from lib/mocks.
 *
 * Refusals the user should see (account not set up, deactivated, ...) are thrown as
 * {@link BackendAuthError} with the backend's code and message.
 */

export const USE_MOCKS = process.env.USE_MOCKS === "true";
export const BACKEND_API_URL = process.env.BACKEND_API_URL ?? "http://localhost:5000/meapi";

/** A refused sign-in: code is the backend's error code (e.g. ACCOUNT_NOT_PROVISIONED). */
export class BackendAuthError extends Error {
  constructor(
    public readonly code: string,
    message: string,
    public readonly status: number
  ) {
    super(message);
  }
}

async function backendFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BACKEND_API_URL}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
      cache: "no-store",
    });
  } catch {
    throw new BackendAuthError("BACKEND_UNAVAILABLE", "The platform API can't be reached", 503);
  }
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    // account codes (ACCOUNT_NOT_PROVISIONED, ...) pass through; generic errors become HTTP_<status>
    const code = typeof body?.error === "string" && /^[A-Z][A-Z_]+$/.test(body.error) ? body.error : `HTTP_${res.status}`;
    throw new BackendAuthError(
      code,
      body?.message ?? `Backend request failed: ${res.status} ${res.statusText}`,
      res.status
    );
  }
  return res.json() as Promise<T>;
}

export function toProfile(user: BackendUser): BackendUserProfile {
  const name = [user.firstName, user.lastName].filter((p) => p && p !== "-").join(" ");
  return {
    id: user.id,
    name: name || user.email,
    email: user.email,
    image: user.imageUrl ?? undefined,
    roles: user.roleNames ?? [],
    permissions: user.permissions ?? [],
    entity: user.entity ? { id: user.entity.id, name: user.entity.name, type: user.entity.type } : null,
    policy: user.policy ?? null,
  };
}

export const backendClient = {
  /**
   * The signed-in user's platform profile for a Keycloak access token: roles, effective
   * permissions, tenant. The first call after sign-in also links the platform user; throws
   * BackendAuthError (e.g. ACCOUNT_NOT_PROVISIONED) when the platform refuses them.
   */
  async profile(accessToken: string): Promise<BackendUserProfile> {
    return toProfile(
      await backendFetch<BackendUser>("/auth/me", { headers: { Authorization: `Bearer ${accessToken}` } })
    );
  },

  /** Like profile(), but null instead of throwing (to refresh a profile we already have). */
  async me(accessToken: string): Promise<BackendUserProfile | null> {
    if (USE_MOCKS) return null;
    return this.profile(accessToken).catch(() => null);
  },
};
