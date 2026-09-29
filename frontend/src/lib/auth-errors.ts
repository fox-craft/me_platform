/**
 * Messages for sign-in failures. Codes come from the backend (AccountAccessException,
 * GlobalExceptionHandler) via NextAuth: `signIn(...).code` for the password form, or
 * `/login?error=<code>` after Google/Microsoft sign-in (see src/auth.ts).
 */
const MESSAGES: Record<string, string> = {
  ACCOUNT_NOT_PROVISIONED:
    "Your account has not been set up on the IITA M&E platform under any entity yet. An administrator has been notified and will contact you.",
  ACCOUNT_DEACTIVATED: "Your account has been deactivated. Contact your administrator.",
  ACCOUNT_DISABLED: "This account is not active on the IITA M&E platform. Contact your administrator.",
  BACKEND_UNAVAILABLE: "The platform can't be reached right now. Please try again in a moment.",
  MISSING_ID_TOKEN: "The sign-in provider didn't return an identity token. Please try again.",
  HTTP_401: "Your sign-in could not be verified. Please try again.",
  credentials: "That email and password combination wasn't recognized.",
  CredentialsSignin: "That email and password combination wasn't recognized.",
  AccessDenied: "Access was denied.",
  OAuthCallbackError: "Sign-in with the provider was cancelled or failed. Please try again.",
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
