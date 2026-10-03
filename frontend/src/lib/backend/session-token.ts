import { getToken } from "next-auth/jwt";

/** Read the backend credentials from the encrypted Auth.js session, server-side only. */
export function readSessionToken(request: Request, environment: NodeJS.ProcessEnv = process.env) {
  // NextAuth uses the configured external URL for cookies, including behind a proxy.
  const url = environment.AUTH_URL ?? environment.NEXTAUTH_URL ?? request.url;
  return getToken({
    req: request,
    secret: environment.AUTH_SECRET ?? environment.NEXTAUTH_SECRET,
    secureCookie: new URL(url).protocol === "https:",
  });
}
