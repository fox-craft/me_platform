import type { BackendAuthResult, BackendUserProfile } from "@/types/index";
import type { User as BackendUser } from "@/types/iam";
import {
  mockLoginWithPassword,
  mockRequestOtp,
  mockVerifyOtp,
  mockLoginWithProvider,
  mockRefreshToken,
} from "@/lib/mocks/backend";

/**
 * Single seam between the Next.js server and the Spring Boot backend's identity
 * endpoints (`BACKEND_API_URL`, e.g. http://localhost:5000/meapi). With
 * `USE_MOCKS=true` every call is served by the in-memory mock instead.
 *
 * Callers (NextAuth in src/auth.ts, the OTP route) only ever import `backendClient`,
 * so switching between mock and real needs no caller changes. Failures the user
 * should see (inactive account, account not set up, ...) are thrown as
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

/** Backend LoginResponse (auth/dto/response/LoginResponse.java). */
interface LoginResponse {
  user: BackendUser;
  accessToken: { token: string; expiryMs: number };
  refreshToken: { token: string; expiryMs: number };
}

async function backendFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BACKEND_API_URL}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
    cache: "no-store",
  });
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
    setPassword: user.setPassword,
    entity: user.entity ? { id: user.entity.id, name: user.entity.name } : null,
    policy: user.policy ?? null,
  };
}

function toAuthResult(response: LoginResponse): BackendAuthResult {
  return {
    user: toProfile(response.user),
    accessToken: response.accessToken.token,
    refreshToken: response.refreshToken.token,
    expiresIn: Math.floor(response.accessToken.expiryMs / 1000),
  };
}

export const backendClient = {
  /** Returns null for wrong credentials; throws BackendAuthError for inactive accounts. */
  async loginWithPassword(email: string, password: string): Promise<BackendAuthResult | null> {
    if (USE_MOCKS) return mockLoginWithPassword(email, password);
    try {
      return toAuthResult(
        await backendFetch<LoginResponse>("/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, password }),
        })
      );
    } catch (e) {
      // wrong credentials: 401 (older backend builds answered 500 "Bad credentials")
      if (e instanceof BackendAuthError && (e.status === 401 || /bad credentials/i.test(e.message))) return null;
      throw e;
    }
  },

  /** Step 1 of the OTP flow: backend validates the ID and dispatches an OTP (not yet on the backend). */
  async requestOtp(uniqueId: string) {
    if (USE_MOCKS) return mockRequestOtp(uniqueId);
    return backendFetch<{ challengeId: string; maskedContact: string }>("/auth/otp/request", {
      method: "POST",
      body: JSON.stringify({ uniqueId }),
    }).catch(() => null);
  },

  /** Step 2 of the OTP flow: backend verifies the code and returns a session. */
  async verifyOtp(challengeId: string, uniqueId: string, otp: string): Promise<BackendAuthResult | null> {
    if (USE_MOCKS) return mockVerifyOtp(challengeId, uniqueId, otp);
    return backendFetch<LoginResponse>("/auth/otp/verify", {
      method: "POST",
      body: JSON.stringify({ challengeId, uniqueId, otp }),
    })
      .then(toAuthResult)
      .catch(() => null);
  },

  /**
   * Entra / Google: NextAuth completed the provider handshake; the backend verifies the
   * provider's id_token, links the provider to the user with that email and issues its own
   * tokens. Throws BackendAuthError (e.g. ACCOUNT_NOT_PROVISIONED) when access is refused.
   */
  async loginWithProvider(
    provider: string,
    profile: {
      providerAccountId: string;
      idToken?: string;
      email?: string | null;
      name?: string | null;
      image?: string | null;
    }
  ): Promise<BackendAuthResult> {
    if (USE_MOCKS) return mockLoginWithProvider(provider, profile);
    if (!profile.idToken) {
      throw new BackendAuthError("MISSING_ID_TOKEN", "The sign-in provider returned no id_token", 400);
    }
    return toAuthResult(
      await backendFetch<LoginResponse>("/auth/social", {
        method: "POST",
        body: JSON.stringify({ provider, idToken: profile.idToken, name: profile.name, image: profile.image }),
      })
    );
  },

  async refreshAccessToken(refreshToken: string): Promise<BackendAuthResult | null> {
    if (USE_MOCKS) {
      const tokens = await mockRefreshToken(refreshToken);
      return tokens ? ({ ...tokens, user: undefined } as unknown as BackendAuthResult) : null;
    }
    return backendFetch<LoginResponse>("/auth/refresh", {
      method: "POST",
      body: JSON.stringify({ refreshToken }),
    })
      .then(toAuthResult)
      .catch(() => null);
  },

  /** The signed-in user's current profile (roles/permissions may have changed since sign-in). */
  async me(accessToken: string): Promise<BackendUserProfile | null> {
    if (USE_MOCKS) return null;
    return backendFetch<BackendUser>("/auth/me", { headers: { Authorization: `Bearer ${accessToken}` } })
      .then(toProfile)
      .catch(() => null);
  },
};
