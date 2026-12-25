import type { Metadata } from "next";
import { SignInError } from "@/components/auth/SignInError";
import { keycloakLogoutUrl } from "@/lib/auth/keycloak";

export const metadata: Metadata = {
  title: "Sign-in problem",
  description:
    "Why your sign-in to the Integrated Data Collection and M&E System was refused, and how to get access.",
};

/**
 * Where a refused sign-in lands (NextAuth's error page): Keycloak signed the user in, but the
 * platform refused them (e.g. ACCOUNT_NOT_PROVISIONED) or the exchange failed.
 */
export default async function SignInErrorPage({ searchParams }: { searchParams: Promise<{ error?: string }> }) {
  const { error } = await searchParams;
  // the Keycloak session is still open: "use a different account" ends it (Keycloak asks to confirm)
  return <SignInError code={error} switchAccountUrl={keycloakLogoutUrl(undefined)} />;
}
