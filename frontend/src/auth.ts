import NextAuth, { CredentialsSignin, type User } from "next-auth";
import type { JWT } from "next-auth/jwt";
import MicrosoftEntraID from "next-auth/providers/microsoft-entra-id";
import Google from "next-auth/providers/google";
import Credentials from "next-auth/providers/credentials";
import { backendClient, BackendAuthError } from "@/lib/backend/backend-client";
import { mockLoginWithProvider } from "@/lib/mocks/backend";
import type { BackendAuthResult } from "@/types/index";

// Entra app registration: AZURE_AD_* (as in .env.local.example) or ENTRA_* names.
export const ENTRA_CLIENT_ID = process.env.AZURE_AD_CLIENT_ID || process.env.ENTRA_CLIENT_ID;
export const ENTRA_CLIENT_SECRET = process.env.AZURE_AD_CLIENT_SECRET || process.env.ENTRA_CLIENT_SECRET;
export const ENTRA_TENANT_ID = process.env.AZURE_AD_TENANT_ID || process.env.ENTRA_TENANT_ID;

/**
 * A refused credentials sign-in. NextAuth hands `code` to the client
 * (signIn(...).code), where the login form maps it to a message.
 */
class BackendSignInError extends CredentialsSignin {
  constructor(code: string) {
    super();
    this.code = code;
  }
}

const providers = [];

// Entra and Google are only registered when their env vars are present so a
// fresh checkout doesn't crash NextAuth with "missing clientId" errors.
if (ENTRA_CLIENT_ID && ENTRA_CLIENT_SECRET) {
  providers.push(
    MicrosoftEntraID({
      clientId: ENTRA_CLIENT_ID,
      clientSecret: ENTRA_CLIENT_SECRET,
      issuer: ENTRA_TENANT_ID ? `https://login.microsoftonline.com/${ENTRA_TENANT_ID}/v2.0` : undefined,
    })
  );
}

if (process.env.GOOGLE_CLIENT_ID && process.env.GOOGLE_CLIENT_SECRET) {
  providers.push(
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET,
    })
  );
}

providers.push(
  // Email + password -> Spring Boot POST /auth/login
  Credentials({
    id: "password",
    name: "Email and password",
    credentials: {
      email: { label: "Email", type: "email" },
      password: { label: "Password", type: "password" },
    },
    async authorize(credentials) {
      if (!credentials?.email || !credentials?.password) return null;
      try {
        const result = await backendClient.loginWithPassword(
          credentials.email as string,
          credentials.password as string
        );
        return result ? backendResultToNextAuthUser(result) : null;
      } catch (e) {
        throw new BackendSignInError(e instanceof BackendAuthError ? e.code : "BACKEND_UNAVAILABLE");
      }
    },
  }),

  // Unique ID (phone / national ID) + OTP -> Spring Boot get-token / verify-token
  Credentials({
    id: "otp",
    name: "ID and OTP",
    credentials: {
      uniqueId: { label: "Unique ID", type: "text" },
      otp: { label: "OTP", type: "text" },
      challengeId: { label: "Challenge ID", type: "text" },
    },
    async authorize(credentials) {
      if (!credentials?.uniqueId || !credentials?.otp || !credentials?.challengeId) return null;
      const result = await backendClient.verifyOtp(
        credentials.challengeId as string,
        credentials.uniqueId as string,
        credentials.otp as string
      );
      return result ? backendResultToNextAuthUser(result) : null;
    },
  })
);

// Dev-only "sign in as" picker so Entra/Google flows can be demoed end to end
// without registering real OAuth applications. Never enable in production.
if (process.env.NEXT_PUBLIC_ENABLE_MOCK_AUTH === "true") {
  providers.push(
    Credentials({
      id: "demo-sso",
      name: "Demo SSO",
      credentials: {
        provider: { label: "Provider", type: "text" },
        demoUserId: { label: "Demo user", type: "text" },
      },
      async authorize(credentials) {
        if (!credentials?.demoUserId) return null;
        const result = await mockLoginWithProvider((credentials.provider as string) ?? "demo", {
          providerAccountId: credentials.demoUserId as string,
          email: undefined,
          name: undefined,
          image: undefined,
        });
        return backendResultToNextAuthUser(result);
      },
    })
  );
}

function backendResultToNextAuthUser(result: BackendAuthResult): User {
  return {
    id: result.user.id,
    name: result.user.name,
    email: result.user.email,
    image: result.user.image,
    backend: result,
  };
}

export const { handlers, auth, signIn, signOut } = NextAuth({
  session: { strategy: "jwt" },
  pages: { signIn: "/login", error: "/login" },
  trustHost: true,
  providers,
  callbacks: {
    async signIn({ user, account, profile }) {
      // Entra / Google: the backend verifies the provider's id_token and exchanges it for
      // a platform session. Users are only set up by admins: an unknown email is refused
      // (and reported to the admins), which we show on the login page via ?error=<code>.
      if (account && (account.provider === "microsoft-entra-id" || account.provider === "google")) {
        try {
          const result = await backendClient.loginWithProvider(account.provider, {
            providerAccountId: account.providerAccountId,
            idToken: account.id_token,
            email: profile?.email ?? user.email,
            name: user.name,
            image: user.image,
          });
          user.backend = result;
          (user as { authProvider?: string }).authProvider = account.provider;
        } catch (e) {
          const code = e instanceof BackendAuthError ? e.code : "BACKEND_UNAVAILABLE";
          return `/login?error=${encodeURIComponent(code)}`;
        }
      }
      return true;
    },

    async jwt({ token, user, account, trigger, session }) {
      // First sign-in: seed the token from the backend session attached in
      // `signIn`/`authorize`.
      if (user?.backend) {
        token.accessToken = user.backend.accessToken;
        token.refreshToken = user.backend.refreshToken;
        token.accessTokenExpires = Date.now() + user.backend.expiresIn * 1000;
        token.profile = user.backend.user;
        token.authProvider =
          account?.provider ?? (user as { authProvider?: string }).authProvider ?? "credentials";
        delete token.error;
        return token;
      }

      // useSession().update(data): NextAuth only runs this (trigger "update") when update is
      // given data, which makes it a POST; a bare update() is a plain session read.
      // Reloads the profile (after a password change, or an admin changed this user's access).
      if (trigger === "update" && token.accessToken) {
        // the backend just accepted the new password: never leave the user stuck on the password page,
        // even if the profile reload below fails
        if ((session as { passwordChanged?: boolean } | undefined)?.passwordChanged && token.profile) {
          token.profile = { ...token.profile, setPassword: false };
        }
        const profile = await backendClient.me(token.accessToken);
        if (profile) token.profile = profile;
        return token;
      }

      // Subsequent requests: keep using the token while it's still fresh.
      if (token.accessTokenExpires && Date.now() < token.accessTokenExpires - 60_000) {
        return token;
      }

      // Otherwise refresh it in the background.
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
        session.user.setPassword = token.profile.setPassword ?? false;
        session.user.entity = token.profile.entity ?? null;
        session.user.policy = token.profile.policy ?? null;
      }
      session.user.authProvider = token.authProvider;
      session.error = token.error;
      // Intentionally not exposing accessToken/refreshToken to the client:
      // the BFF route (src/app/api/backend/[...path]/route.ts) reads them
      // from the server-side JWT instead.
      return session;
    },
  },
});

/** Rotates the backend tokens; the backend also returns the current profile, which we keep. */
async function refreshAccessToken(token: JWT): Promise<JWT> {
  try {
    if (!token.refreshToken) throw new Error("Missing refresh token");
    const refreshed = await backendClient.refreshAccessToken(token.refreshToken);
    if (!refreshed) throw new Error("Refresh rejected by backend");
    return {
      ...token,
      accessToken: refreshed.accessToken,
      refreshToken: refreshed.refreshToken ?? token.refreshToken,
      accessTokenExpires: Date.now() + refreshed.expiresIn * 1000,
      profile: refreshed.user ?? token.profile,
      error: undefined,
    };
  } catch {
    return { ...token, error: "RefreshAccessTokenError" };
  }
}
