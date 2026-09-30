import assert from "node:assert/strict";
import { test } from "node:test";
import { encode } from "next-auth/jwt";
import { readSessionToken } from "../src/lib/backend/session-token.ts";

const secret = "test-session-secret-with-sufficient-length";

async function request(url, cookieName, chunks = false) {
  const token = await encode({ secret, salt: cookieName, token: { accessToken: "backend-token" } });
  const cookie = chunks
    ? `${cookieName}.0=${token.slice(0, 100)}; ${cookieName}.1=${token.slice(100)}`
    : `${cookieName}=${token}`;
  return new Request(url, { headers: { cookie } });
}

test("reads HTTP sessions using the documented NEXTAUTH_SECRET", async () => {
  const req = await request("http://localhost:3000/api/backend/v2/kpis", "authjs.session-token");
  const token = await readSessionToken(req, { NEXTAUTH_SECRET: secret });
  assert.equal(token.accessToken, "backend-token");
});

test("reads secure HTTPS sessions", async () => {
  const req = await request("https://me.example.org/api/backend/v2/kpis", "__Secure-authjs.session-token");
  const token = await readSessionToken(req, { AUTH_SECRET: secret });
  assert.equal(token.accessToken, "backend-token");
});

test("uses configured external HTTPS URL behind an HTTP reverse proxy", async () => {
  const req = await request("http://frontend:3000/api/backend/v2/kpis", "__Secure-authjs.session-token", true);
  const token = await readSessionToken(req, { NEXTAUTH_SECRET: secret, NEXTAUTH_URL: "https://me.example.org" });
  assert.equal(token.accessToken, "backend-token");
});

test("AUTH_URL and AUTH_SECRET take precedence over legacy variables", async () => {
  const req = await request("https://internal.example.org/api/backend/v2/kpis", "authjs.session-token");
  const token = await readSessionToken(req, {
    AUTH_SECRET: secret, NEXTAUTH_SECRET: "old-secret",
    AUTH_URL: "http://localhost:3000", NEXTAUTH_URL: "https://me.example.org",
  });
  assert.equal(token.accessToken, "backend-token");
});

test("rejects cookies encrypted with another secret", async () => {
  const req = await request("http://localhost:3000/api/backend/v2/kpis", "authjs.session-token");
  assert.equal(await readSessionToken(req, { AUTH_SECRET: "another-secret" }), null);
});

test("returns null without a session cookie", async () => {
  assert.equal(await readSessionToken(new Request("https://me.example.org/api/backend/v2/kpis"),
    { AUTH_SECRET: secret }), null);
});
