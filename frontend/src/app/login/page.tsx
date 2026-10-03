import type { Metadata } from "next";
import { LoginView } from "@/components/auth/LoginView";
import { USE_MOCKS } from "@/lib/backend/backend-client";
import { keycloakLogoutUrl } from "@/lib/auth/keycloak";

export const metadata: Metadata = {
  title: "Sign in · IITA M&E Platform",
};

/**
 * Sign-in hands over to Keycloak's branded login page (email/password or the organisation's
 * SSO). This page only shows itself when sign-in was refused (?error=) or in mock mode.
 */
export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ callbackUrl?: string; error?: string; idp?: string }>;
}) {
  const { callbackUrl, error, idp } = await searchParams;
  return (
    <LoginView
      callbackUrl={callbackUrl || "/"}
      error={error}
      identityProvider={idp}
      mocksEnabled={USE_MOCKS}
      // after a refusal the Keycloak session is still open: "use a different account" ends it
      switchAccountUrl={keycloakLogoutUrl(undefined)}
    />
  );
}
