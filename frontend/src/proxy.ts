import { NextResponse } from "next/server";
import { auth } from "@/auth";

const PASSWORD_PAGE = "/account/password";

export default auth((req) => {
  const isLoggedIn = !!req.auth;
  const { pathname } = req.nextUrl;
  const isLoginRoute = pathname.startsWith("/login");

  if (isLoginRoute) {
    if (isLoggedIn) {
      return NextResponse.redirect(new URL("/dashboard", req.nextUrl));
    }
    return NextResponse.next();
  }

  if (!isLoggedIn) {
    const loginUrl = new URL("/login", req.nextUrl);
    loginUrl.searchParams.set("callbackUrl", pathname);
    return NextResponse.redirect(loginUrl);
  }

  // Invited users must replace their temporary password before using the app. The BFF
  // (/api/backend) stays reachable so the password page can submit the change.
  if (req.auth?.user?.setPassword && pathname !== PASSWORD_PAGE && !pathname.startsWith("/api/")) {
    const passwordUrl = new URL(PASSWORD_PAGE, req.nextUrl);
    passwordUrl.searchParams.set("callbackUrl", pathname);
    return NextResponse.redirect(passwordUrl);
  }

  return NextResponse.next();
});

export const config = {
  // Run on every route except static assets and the NextAuth API routes
  // (those must stay reachable while unauthenticated).
  matcher: ["/((?!api/auth|_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpe?g|gif|webp|ico)$).*)"],
};
