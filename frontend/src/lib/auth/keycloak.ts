/**
 * Keycloak (the platform's identity provider) as the Next.js server sees it. Server-only:
 * the URLs come from runtime env, so the same image works on any domain.
 *
 * AUTH_KEYCLOAK_ISSUER is the realm's public URL (e.g. http://auth.me.test/realms/iita). The
 * server must reach that same URL (in Docker through the gateway's network alias), because
 * Auth.js validates the issuer of the tokens against it.
 */
export const KEYCLOAK_ISSUER = process.env.AUTH_KEYCLOAK_ISSUER?.replace(/\/$/, "");
export const KEYCLOAK_CLIENT_ID = process.env.AUTH_KEYCLOAK_ID ?? "me-web";
export const KEYCLOAK_CLIENT_SECRET = process.env.AUTH_KEYCLOAK_SECRET;

/** The app's public base URL (AUTH_URL), for redirects back from Keycloak. */
export function appBaseUrl(fallback?: string): string {
  return (process.env.AUTH_URL ?? process.env.NEXTAUTH_URL ?? fallback ?? "http://localhost:3000").replace(/\/$/, "");
}

/** Keycloak's account console: profile, password, two-factor and active sessions. */
export function keycloakAccountUrl(): string | null {
  return KEYCLOAK_ISSUER ? `${KEYCLOAK_ISSUER}/account` : null;
}

/**
 * RP-initiated logout: ends the Keycloak session (so the next sign-in asks for credentials
 * again) and comes back to postLogoutPath. With the id_token Keycloak logs out straight away;
 * without it, it asks the user to confirm.
 */
export function keycloakLogoutUrl(idToken: string | undefined, postLogoutPath = "/login"): string | null {
  if (!KEYCLOAK_ISSUER) return null;
  const params = new URLSearchParams({
    client_id: KEYCLOAK_CLIENT_ID,
    post_logout_redirect_uri: `${appBaseUrl()}${postLogoutPath}`,
  });
  if (idToken) params.set("id_token_hint", idToken);
  return `${KEYCLOAK_ISSUER}/protocol/openid-connect/logout?${params}`;
}

/** Exchanges a Keycloak refresh token for new tokens; null when Keycloak refuses (session ended). */
export async function refreshKeycloakTokens(refreshToken: string): Promise<{
  accessToken: string;
  refreshToken?: string;
  idToken?: string;
  expiresIn: number;
} | null> {
  if (!KEYCLOAK_ISSUER) return null;
  const res = await fetch(`${KEYCLOAK_ISSUER}/protocol/openid-connect/token`, {
    method: "POST",
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({
      grant_type: "refresh_token",
      client_id: KEYCLOAK_CLIENT_ID,
      client_secret: KEYCLOAK_CLIENT_SECRET ?? "",
      refresh_token: refreshToken,
    }),
    cache: "no-store",
  });
  if (!res.ok) return null;
  const body = await res.json();
  return {
    accessToken: body.access_token,
    refreshToken: body.refresh_token,
    idToken: body.id_token,
    expiresIn: body.expires_in ?? 300,
  };
}
