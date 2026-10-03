import { NextResponse } from "next/server";
import { signOut } from "@/auth";
import { readSessionToken } from "@/lib/backend/session-token";
import { appBaseUrl, keycloakLogoutUrl } from "@/lib/auth/keycloak";

/**
 * Single sign-out: ends this app's session, then Keycloak's (RP-initiated logout with the
 * id_token as hint), so apps sharing the Keycloak sign-in ask for credentials again.
 * Keycloak then returns to /login.
 */
export async function GET(request: Request) {
  const token = await readSessionToken(request);
  const keycloakLogout = token?.authProvider === "keycloak" ? keycloakLogoutUrl(token.idToken) : null;
  await signOut({ redirect: false });
  return NextResponse.redirect(keycloakLogout ?? `${appBaseUrl(new URL(request.url).origin)}/login`);
}
