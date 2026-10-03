"use client";

import * as React from "react";
import { useSession } from "next-auth/react";
import { useRouter } from "next/navigation";

/**
 * When the background token refresh fails (the Keycloak session ended or the account was
 * disabled), send the user to sign in again instead of leaving them with failing API calls.
 */
export function SessionErrorRedirect() {
  const { data: session } = useSession();
  const router = useRouter();
  const expired = session?.error === "RefreshAccessTokenError";
  React.useEffect(() => {
    if (expired) router.replace("/login?error=RefreshAccessTokenError");
  }, [expired, router]);
  return null;
}
