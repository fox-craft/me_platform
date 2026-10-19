import { signOut } from "@/auth";

/**
 * Keycloak's front-channel logout: when a Keycloak session ends (here, in KoboToolbox or in
 * Keycloak's own consoles), its logout page loads this URL in an iframe, with this app's
 * cookies since it is the same site. Ending this app's session here is what makes signing out
 * anywhere sign out everywhere. Must answer 200 and be frameable.
 */
export async function GET() {
  await signOut({ redirect: false });
  return new Response(null, { status: 200, headers: { "Cache-Control": "no-store" } });
}
