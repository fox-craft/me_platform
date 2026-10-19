import { NextResponse } from "next/server";
import { signOut } from "@/auth";
import { readSessionToken } from "@/lib/backend/session-token";
import { appBaseUrl, keycloakLogoutUrl } from "@/lib/auth/keycloak";

/**
 * Single sign-out: ends this app's session, then Keycloak's (RP-initiated logout with the
 * id_token as hint), so apps sharing the Keycloak sign-in ask for credentials again.
 * Keycloak's logout page also ends the other apps' sessions (front-channel logout, see
 * frontchannel-logout/ and keycloak/configure_logout.py), then returns to /login.
 * KoboToolbox's sign-out comes through here too; without an app session there is no id_token to
 * hint with, so Keycloak asks to confirm rather than leaving its session open.
 */
export async function GET(request: Request) {
  const token = await readSessionToken(request);
  const keycloakLogout = keycloakLogoutUrl(token?.idToken);
  await signOut({ redirect: false });
  return NextResponse.redirect(keycloakLogout ?? `${appBaseUrl(new URL(request.url).origin)}/login`);
}
