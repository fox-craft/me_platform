import { signIn } from "@/auth";

/**
 * Sign-in is Keycloak's: there is no sign-in page in the app. This route only hands over to
 * Keycloak's branded login (NextAuth sends unauthenticated users here, and so do Keycloak's
 * invitation and password emails once the user is done). `callbackUrl` is where to land after
 * signing in (same-site paths only); `idp` skips Keycloak's chooser and goes straight to that
 * organisation's SSO (kc_idp_hint).
 */
export async function GET(request: Request) {
  const params = new URL(request.url).searchParams;
  const callbackUrl = params.get("callbackUrl");
  const redirectTo = callbackUrl && callbackUrl.startsWith("/") && !callbackUrl.startsWith("//") ? callbackUrl : "/";
  const idp = params.get("idp");
  await signIn("keycloak", { redirectTo }, idp ? { kc_idp_hint: idp } : undefined);
}
