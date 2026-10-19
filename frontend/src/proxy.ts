import { NextResponse } from "next/server";
import { auth } from "@/auth";

/**
 * Optimistic route guard: signed-out users (or sessions whose Keycloak refresh failed) go to
 * /login, which hands straight over to Keycloak and comes back to callbackUrl.
 */
export default auth((req) => {
  const isLoggedIn = !!req.auth && !req.auth.error;
  const { pathname, search } = req.nextUrl;

  // /login starts the Keycloak sign-in; /auth/error explains a refused one
  if (pathname === "/login" || pathname.startsWith("/auth/error")) {
    if (isLoggedIn && pathname === "/login") {
      return NextResponse.redirect(new URL("/", req.nextUrl));
    }
    return NextResponse.next();
  }

  if (!isLoggedIn) {
    const loginUrl = new URL("/login", req.nextUrl);
    if (pathname !== "/") loginUrl.searchParams.set("callbackUrl", pathname + search);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
});

export const config = {
  // Run on every route except static assets and the NextAuth API routes
  // (those must stay reachable while unauthenticated).
  matcher: ["/((?!api/auth|_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpe?g|gif|webp|ico)$).*)"],
};
