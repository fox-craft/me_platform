import { randomBytes, randomUUID } from "crypto";
import type { BackendAuthResult, Role } from "@/types/index";
import { findUserByEmail, findUserByUniqueId, toBackendUser, ROLE_PERMISSIONS, MOCK_USERS } from "./users";

/** Mock access tokens are short-lived on purpose so the background refresh
 * flow (see auth.ts + SessionProvider refetchInterval) is easy to observe. */
const ACCESS_TOKEN_TTL_SECONDS = 5 * 60;

function issueTokens(): { accessToken: string; refreshToken: string; expiresIn: number } {
  return {
    accessToken: `mock_at_${randomBytes(16).toString("hex")}`,
    refreshToken: `mock_rt_${randomBytes(16).toString("hex")}`,
    expiresIn: ACCESS_TOKEN_TTL_SECONDS,
  };
}

// In-memory refresh token registry so mockRefreshToken can validate/rotate.
const refreshTokenStore = new Map<string, { userId: string }>();

// In-memory OTP challenge registry: challengeId -> { uniqueId, otp, expires }
interface OtpChallenge {
  uniqueId: string;
  otp: string;
  expiresAt: number;
}
const otpStore = new Map<string, OtpChallenge>();

export const DEV_OTP_CODE = "123456";

export async function mockLoginWithPassword(
  email: string,
  password: string
): Promise<BackendAuthResult | null> {
  const record = findUserByEmail(email);
  if (!record || record.password !== password) return null;
  const tokens = issueTokens();
  refreshTokenStore.set(tokens.refreshToken, { userId: record.id });
  return { user: toBackendUser(record), ...tokens };
}

export async function mockRequestOtp(
  uniqueId: string
): Promise<{ challengeId: string; maskedContact: string; devOtp: string } | null> {
  const record = findUserByUniqueId(uniqueId);
  if (!record) return null;
  const challengeId = randomUUID();
  otpStore.set(challengeId, {
    uniqueId,
    otp: DEV_OTP_CODE,
    expiresAt: Date.now() + 5 * 60 * 1000,
  });
  const masked = uniqueId.length > 4 ? `••••${uniqueId.slice(-4)}` : "••••";
  return { challengeId, maskedContact: masked, devOtp: DEV_OTP_CODE };
}

export async function mockVerifyOtp(
  challengeId: string,
  uniqueId: string,
  otp: string
): Promise<BackendAuthResult | null> {
  const challenge = otpStore.get(challengeId);
  if (!challenge) return null;
  if (challenge.uniqueId !== uniqueId) return null;
  if (challenge.expiresAt < Date.now()) {
    otpStore.delete(challengeId);
    return null;
  }
  if (challenge.otp !== otp) return null;
  otpStore.delete(challengeId);

  const record = findUserByUniqueId(uniqueId);
  if (!record) return null;
  const tokens = issueTokens();
  refreshTokenStore.set(tokens.refreshToken, { userId: record.id });
  return { user: toBackendUser(record), ...tokens };
}

export async function mockLoginWithProvider(
  provider: string,
  profile: { providerAccountId: string; email?: string | null; name?: string | null; image?: string | null }
): Promise<BackendAuthResult> {
  // Registration/login-on-first-sight: find an existing mock user by email,
  // otherwise provision a lightweight ME_OFFICER account for the demo.
  const existing = profile.email ? findUserByEmail(profile.email) : undefined;
  const role: Role = existing?.role ?? "ME_OFFICER";
  const tokens = issueTokens();
  refreshTokenStore.set(tokens.refreshToken, { userId: existing?.id ?? profile.providerAccountId });
  return {
    user: {
      id: existing?.id ?? `sso-${provider}-${profile.providerAccountId}`,
      name: existing?.name ?? profile.name ?? "IITA Staff",
      email: profile.email ?? existing?.email ?? "",
      image: profile.image ?? existing?.image,
      roles: [role],
      permissions: ROLE_PERMISSIONS[role],
    },
    ...tokens,
  };
}

export async function mockRefreshToken(
  refreshToken: string
): Promise<{ accessToken: string; refreshToken: string; expiresIn: number } | null> {
  const entry = refreshTokenStore.get(refreshToken);
  if (!entry) return null;
  refreshTokenStore.delete(refreshToken);
  const tokens = issueTokens();
  refreshTokenStore.set(tokens.refreshToken, entry);
  return tokens;
}

export function mockListDemoAccounts() {
  return MOCK_USERS.map((u) => ({
    id: u.id,
    name: u.name,
    role: u.role,
    email: u.email,
    uniqueId: u.uniqueId,
  }));
}
