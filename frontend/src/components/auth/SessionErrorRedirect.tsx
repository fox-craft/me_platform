"use client";

import * as React from "react";
import { signIn, useSession } from "next-auth/react";

/**
 * When the background token refresh fails (the Keycloak session ended or the account was
 * disabled), sign in again through Keycloak instead of leaving the user with failing API calls.
 */
export function SessionErrorRedirect() {
  const { data: session } = useSession();
  const expired = session?.error === "RefreshAccessTokenError";
  React.useEffect(() => {
    if (expired) void signIn("keycloak", { redirectTo: window.location.pathname + window.location.search });
  }, [expired]);
  return null;
}
