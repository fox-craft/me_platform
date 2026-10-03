import type { DefaultSession } from "next-auth";
import type { Role, Permission, BackendAuthResult, BackendUserProfile, AccessPolicy, TenantRef } from "@/types/index";

declare module "next-auth" {
  interface Session {
    user: {
      id: string;
      roles: Role[];
      permissions: Permission[];
      authProvider?: string;
      entity?: TenantRef | null;
      policy?: AccessPolicy | null;
    } & DefaultSession["user"];
    /** Set when a silent token refresh has failed; the client should force a re-login. */
    error?: "RefreshAccessTokenError";
  }

  interface User {
    /** The platform profile, attached in the `signIn` callback and consumed once by `jwt`. */
    profile?: BackendUserProfile;
    /** USE_MOCKS demo sign-in: tokens and profile from lib/mocks. */
    backend?: BackendAuthResult;
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    accessToken?: string;
    refreshToken?: string;
    /** Keycloak's id_token, kept for logout (id_token_hint). */
    idToken?: string;
    accessTokenExpires?: number;
    authProvider?: string;
    profile?: BackendUserProfile;
    error?: "RefreshAccessTokenError";
  }
}
