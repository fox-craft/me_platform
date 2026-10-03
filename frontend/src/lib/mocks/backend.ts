import { randomBytes } from "crypto";
import type { BackendAuthResult } from "@/types/index";
import { findUserByEmail, toBackendUser, MOCK_USERS } from "./users";

/**
 * USE_MOCKS=true only: demo sign-in without Keycloak or the Spring Boot backend (see auth.ts).
 * Mock access tokens are short-lived on purpose so the background refresh is easy to observe.
 */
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

export async function mockLoginWithPassword(email: string, password: string): Promise<BackendAuthResult | null> {
  const record = findUserByEmail(email);
  if (!record || record.password !== password) return null;
  const tokens = issueTokens();
  refreshTokenStore.set(tokens.refreshToken, { userId: record.id });
  return { user: toBackendUser(record), ...tokens };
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
  return MOCK_USERS.map((u) => ({ id: u.id, name: u.name, role: u.role, email: u.email }));
}
