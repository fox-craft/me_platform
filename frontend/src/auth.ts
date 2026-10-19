import NextAuth from "next-auth";
import type { JWT } from "next-auth/jwt";
import Keycloak from "next-auth/providers/keycloak";
import { backendClient, BackendAuthError } from "@/lib/backend/backend-client";
import { KEYCLOAK_CLIENT_ID, KEYCLOAK_CLIENT_SECRET, KEYCLOAK_ISSUER, refreshKeycloakTokens } from "@/lib/auth/keycloak";

/**
 * Sign-in goes through Keycloak (OIDC authorization code + PKCE): it shows the branded login
 * page, checks the password or federates to an organisation's SSO, and issues the tokens.
 * Right after, the Spring Boot API turns the access token into the user's platform profile
 * (roles, permissions, tenant) via /auth/me, refusing users it hasn't set up.
 */
export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt" },
  // no pages of our own for signing in: /login only hands over to Keycloak; refusals land on /auth/error
  pages: { signIn: "/login", error: "/auth/error" },
  trustHost: true,
  providers: [
    Keycloak({
      issuer: KEYCLOAK_ISSUER,
      clientId: KEYCLOAK_CLIENT_ID,
      clientSecret: KEYCLOAK_CLIENT_SECRET,
    }),
  ],
  callbacks: {
    async signIn({ user, account }) {
      // The platform decides who may use it: an unknown user is recorded as an access request
      // (the admins are emailed) and refused, which /auth/error shows via ?error=<code>.
      if (account?.provider === "keycloak") {
        if (!account.access_token) return "/auth/error?error=OAuthCallbackError";
        try {
          user.profile = await backendClient.profile(account.access_token);
        } catch (e) {
          const code = e instanceof BackendAuthError ? e.code : "BACKEND_UNAVAILABLE";
          return `/auth/error?error=${encodeURIComponent(code)}`;
        }
      }
      return true;
    },

    async jwt({ token, user, account, trigger }) {
      // Sign-in: keep Keycloak's tokens (server-side only, in the encrypted session cookie).
      if (account && user) {
        token.accessToken = account.access_token;
        token.refreshToken = account.refresh_token;
        token.idToken = account.id_token;
        token.accessTokenExpires = (account.expires_at ?? Math.floor(Date.now() / 1000) + 300) * 1000;
        token.profile = user.profile;
        token.authProvider = account.provider;
        delete token.error;
        return token;
      }

      // useSession().update(data): reload the profile (e.g. an admin changed this user's access).
      if (trigger === "update" && token.accessToken) {
        const profile = await backendClient.me(token.accessToken);
        if (profile) token.profile = profile;
        return token;
      }

      // Keep using the access token while it's fresh; refresh it (and the profile) shortly before
      // it expires. SessionProvider polls every 4 minutes, so this runs in the background.
      if (token.accessTokenExpires && Date.now() < token.accessTokenExpires - 60_000) {
        return token;
      }
      return refreshAccessToken(token);
    },

    async session({ session, token }) {
      if (token.profile) {
        session.user.id = token.profile.id;
        session.user.name = token.profile.name;
        session.user.email = token.profile.email;
        session.user.image = token.profile.image;
        session.user.roles = token.profile.roles;
        session.user.permissions = token.profile.permissions;
        session.user.entity = token.profile.entity ?? null;
        session.user.policy = token.profile.policy ?? null;
      }
      session.user.authProvider = token.authProvider;
      session.error = token.error;
      // Never expose the tokens to the client: the BFF (src/app/api/backend/[...path]/route.ts)
      // and the logout route read them from the server-side JWT.
      return session;
    },
  },
});

/**
 * New tokens from Keycloak, and the current profile with them, so role and
 * permission changes reach the UI within one token lifetime. A refused refresh (Keycloak
 * session ended, user disabled) marks the session; the app then sends the user to sign in.
 */
async function refreshAccessToken(token: JWT): Promise<JWT> {
  try {
    if (!token.refreshToken) throw new Error("Missing refresh token");
    const refreshed = await refreshKeycloakTokens(token.refreshToken);
    if (!refreshed) throw new Error("Refresh rejected by Keycloak");
    const profile = await backendClient.me(refreshed.accessToken);
    return {
      ...token,
      accessToken: refreshed.accessToken,
      refreshToken: refreshed.refreshToken ?? token.refreshToken,
      idToken: refreshed.idToken ?? token.idToken,
      accessTokenExpires: Date.now() + refreshed.expiresIn * 1000,
      profile: profile ?? token.profile,
      error: undefined,
    };
  } catch {
    return { ...token, error: "RefreshAccessTokenError" };
  }
}
