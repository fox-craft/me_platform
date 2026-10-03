/**
 * Messages for sign-in failures, shown on /login?error=<code>. Codes come from the backend
 * (/auth/me refusing a Keycloak user: AccountAccessException, JwtAuthenticationEntryPoint) or
 * from NextAuth (OAuthCallbackError, Configuration, ...); see src/auth.ts.
 */
const MESSAGES: Record<string, string> = {
  ACCOUNT_NOT_PROVISIONED:
    "Your account has not been set up on the IITA M&E platform under any entity yet. An administrator has been notified and will contact you.",
  ACCOUNT_DEACTIVATED: "Your account has been deactivated. Contact your administrator.",
  ACCOUNT_DISABLED: "This account is not active on the IITA M&E platform. Contact your administrator.",
  BACKEND_UNAVAILABLE: "The platform can't be reached right now. Please try again in a moment.",
  HTTP_401: "Your sign-in could not be verified. Please try again.",
  credentials: "That email and password combination wasn't recognized.",
  CredentialsSignin: "That email and password combination wasn't recognized.",
  AccessDenied: "Access was denied.",
  OAuthCallbackError: "Sign-in was cancelled or failed. Please try again.",
  OAuthSignin: "Sign-in couldn't be started. Please try again.",
  RefreshAccessTokenError: "Your session has ended. Please sign in again.",
  Configuration: "Sign-in is misconfigured on the server. Contact your administrator.",
};

export function signInErrorMessage(code?: string | null): string | null {
  if (!code) return null;
  return MESSAGES[code] ?? "Sign-in failed. Please try again.";
}

/** Not-provisioned is expected and informative, not an error. */
export function signInErrorSeverity(code?: string | null): "info" | "error" {
  return code === "ACCOUNT_NOT_PROVISIONED" ? "info" : "error";
}
