import type { DefaultSession } from "next-auth";
import type { Role, Permission, BackendAuthResult, BackendUserProfile, AccessPolicy } from "@/types/index";

declare module "next-auth" {
  interface Session {
    user: {
      id: string;
      roles: Role[];
      permissions: Permission[];
      authProvider?: string;
      /** true until the invited user replaces their temporary password */
      setPassword?: boolean;
      entity?: { id: string; name: string } | null;
      policy?: AccessPolicy | null;
    } & DefaultSession["user"];
    /** Set when a silent token refresh has failed; the client should force a re-login. */
    error?: "RefreshAccessTokenError";
  }

  interface User {
    /** Attached in the `signIn`/`authorize` step, consumed once by the `jwt` callback. */
    backend?: BackendAuthResult;
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    accessToken?: string;
    refreshToken?: string;
    accessTokenExpires?: number;
    authProvider?: string;
    profile?: BackendUserProfile;
    error?: "RefreshAccessTokenError";
  }
}
