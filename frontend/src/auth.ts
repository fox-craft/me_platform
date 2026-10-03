import NextAuth, { type User } from "next-auth";
import type { JWT } from "next-auth/jwt";
import Keycloak from "next-auth/providers/keycloak";
import Credentials from "next-auth/providers/credentials";
import { backendClient, BackendAuthError, USE_MOCKS } from "@/lib/backend/backend-client";
import { KEYCLOAK_CLIENT_ID, KEYCLOAK_CLIENT_SECRET, KEYCLOAK_ISSUER, refreshKeycloakTokens } from "@/lib/auth/keycloak";
import { mockLoginWithPassword, mockRefreshToken } from "@/lib/mocks/backend";
import type { BackendAuthResult } from "@/types/index";

/**
 * Sign-in goes through Keycloak (OIDC authorization code + PKCE): it shows the branded login
 * page, checks the password or federates to an organisation's SSO, and issues the tokens.
 * Right after, the Spring Boot API turns the access token into the user's platform profile
 * (roles, permissions, tenant) via /auth/me, refusing users it hasn't set up.
 *
 * USE_MOCKS=true replaces all of that with demo accounts (lib/mocks), for running the UI alone.
 */
const providers = USE_MOCKS
  ? [
      Credentials({
        id: "password",
        name: "Demo account",
        credentials: {
          email: { label: "Email", type: "email" },
          password: { label: "Password", type: "password" },
        },
        async authorize(credentials) {
          if (!credentials?.email || !credentials?.password) return null;
          const result = await mockLoginWithPassword(credentials.email as string, credentials.password as string);
          return result ? mockUser(result) : null;
        },
      }),
    ]
  : [
      Keycloak({
        issuer: KEYCLOAK_ISSUER,
        clientId: KEYCLOAK_CLIENT_ID,
        clientSecret: KEYCLOAK_CLIENT_SECRET,
      }),
    ];

function mockUser(result: BackendAuthResult): User {
  return { id: result.user.id, name: result.user.name, email: result.user.email, backend: result };
}

export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt" },
  pages: { signIn: "/login", error: "/login" },
  trustHost: true,
  providers,
  callbacks: {
    async signIn({ user, account }) {
      // The platform decides who may use it: an unknown user is recorded as an access request
      // (the admins are emailed) and refused, which the login page shows via ?error=<code>.
      if (account?.provider === "keycloak") {
        if (!account.access_token) return "/login?error=OAuthCallbackError";
        try {
          user.profile = await backendClient.profile(account.access_token);
        } catch (e) {
          const code = e instanceof BackendAuthError ? e.code : "BACKEND_UNAVAILABLE";
          return `/login?error=${encodeURIComponent(code)}`;
        }
      }
      return true;
    },

    async jwt({ token, user, account, trigger }) {
      // Sign-in: keep Keycloak's tokens (server-side only, in the encrypted session cookie).
      if (account && user) {
        if (account.provider === "keycloak") {
          token.accessToken = account.access_token;
          token.refreshToken = account.refresh_token;
          token.idToken = account.id_token;
          token.accessTokenExpires = (account.expires_at ?? Math.floor(Date.now() / 1000) + 300) * 1000;
          token.profile = user.profile;
        } else if (user.backend) {
          token.accessToken = user.backend.accessToken;
          token.refreshToken = user.backend.refreshToken;
          token.accessTokenExpires = Date.now() + user.backend.expiresIn * 1000;
          token.profile = user.backend.user;
        }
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
 * New tokens from Keycloak (or the mock), and the current profile with them, so role and
 * permission changes reach the UI within one token lifetime. A refused refresh (Keycloak
 * session ended, user disabled) marks the session; the app then sends the user to sign in.
 */
async function refreshAccessToken(token: JWT): Promise<JWT> {
  try {
    if (!token.refreshToken) throw new Error("Missing refresh token");
    if (USE_MOCKS) {
      const tokens = await mockRefreshToken(token.refreshToken);
      if (!tokens) throw new Error("Refresh rejected");
      return { ...token, ...tokens, accessTokenExpires: Date.now() + tokens.expiresIn * 1000, error: undefined };
    }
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
