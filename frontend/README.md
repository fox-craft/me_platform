# IITA M&E Platform — Frontend

Monitoring & Evaluation web app for the International Institute of Tropical
Agriculture (IITA), built with Next.js (App Router), MUI, and NextAuth v5.
This package covers the application shell, authentication, theming, and the
backend-for-frontend (BFF) wiring described in the brief. It is meant to be
built on top of as the Spring Boot backend and remaining screens come online.

## Getting started

```bash
npm install
cp .env.local.example .env.local   # generate NEXTAUTH_SECRET with: npx auth secret
npm run dev
```

Open http://localhost:3000 — you'll land on `/login`. With the default
`.env.local` (mocks on, no real OAuth apps configured) you can sign in with:

| Method | Credentials |
|---|---|
| Email & password | `admin@iita.org`, `program.admin@iita.org`, or `me.officer@iita.org` / `Passw0rd!` |
| Unique ID + OTP | ID `254712345678`, then the on-screen demo code |
| SSO | "Continue as demo Microsoft/Google user" (no real Azure/Google app needed) |

Set `AZURE_AD_CLIENT_ID`/`GOOGLE_CLIENT_ID` (+ secrets) in `.env.local` to
exercise the real OAuth flows instead of the demo picker.

## Authentication regression tests

Run `npm run test:auth` with Node.js 22.18 or later. These tests exercise the real
Auth.js cookie encryption and decoding for HTTP, HTTPS, and reverse-proxy URLs.

## Architecture

- **App Router route groups** — `src/app/(main)` (Dashboards, Programs,
  Projects, Reports — top filter bar) and `src/app/(admin)` (M&E Framework,
  Identity & Access — no filter bar) both render through the same
  `<AppShell>`/`<Sidebar>`, which is how the sidebar can show both sections
  at once while the top bar still differs per area. `/login` sits outside
  both groups with its own centered layout.
- **Auth** — `src/auth.ts` configures NextAuth v5 with four sign-in methods:
  Microsoft Entra ID, Google, email/password, and unique-ID + OTP. Entra and
  Google run through NextAuth's OAuth handshake; on success the `signIn`
  callback exchanges the provider profile for a backend session via
  `backendClient.loginWithProvider`. Password and OTP are `Credentials`
  providers whose `authorize()` calls the same `backendClient`. All four
  converge on one JWT shape (`accessToken`, `refreshToken`,
  `accessTokenExpires`, `profile`), and `session.user` only ever exposes the
  *profile* (id, roles, permissions) — never the tokens.
- **Background token refresh** — `<SessionProvider refetchInterval={240}>`
  (in `src/app/providers.tsx`) polls `/api/auth/session` every 4 minutes and
  on window focus. Each poll runs the `jwt` callback in `auth.ts`, which
  refreshes the access token via `backendClient.refreshAccessToken` once it's
  within 60s of expiring. If the backend rejects the refresh, `session.error`
  is set to `RefreshAccessTokenError` for the UI to act on.
- **BFF proxy** — `src/app/api/backend/[...path]/route.ts` is the single
  route handling every backend call. It reads the access token straight off
  the encrypted session cookie via `getToken()` (never sent to the browser),
  forwards the request to `BACKEND_API_URL`, and streams the response back.
  While `USE_MOCKS=true` it instead serves fixtures from
  `src/lib/mocks/fixtures.ts` so pages have realistic data before the Spring
  Boot endpoints exist. Client components call it through
  `src/lib/api-client.ts` (`apiGet`/`apiMutate`), never the backend directly.
- **Mock backend** — `src/lib/mocks/backend.ts` + `src/lib/mocks/users.ts`
  simulate the Spring Boot identity endpoints (sign-in, OTP request/verify,
  social login, refresh) in memory. `src/lib/backend/backend-client.ts` is
  the only seam between NextAuth and these mocks — flip `USE_MOCKS=false`
  and point `BACKEND_API_URL` at the real API once it exists; no caller code
  changes.
- **Theme** — `src/lib/theme/theme.ts` defines the IITA palette (navy
  `#07162a`, orange `#f26522`, white, warm black `#180a03`) and a light/dark
  MUI theme pair. `src/lib/theme/theme-context.tsx` provides the mode toggle
  (persisted to `localStorage`, defaults to the OS preference), surfaced from
  the user menu in the sidebar.
- **Permissions** — `src/lib/permissions.ts` exports `hasPermission`,
  `filterMenuByPermission` (used by the sidebar to hide items/sections a
  role can't see), the `usePermissions()` hook, and a `<Can permission="…">`
  gate for conditionally rendering or disabling UI. Permission strings are
  `resource:action` (e.g. `programs:view`) with `"*"` and namespace
  wildcards (`"admin:*"`) supported. Roles → permissions are seeded in
  `src/lib/mocks/users.ts`; in production these come back as JWT claims from
  the backend instead.

## Current status / what's stubbed

This package is a working application shell, not a finished product:

- Dashboard, Programs, Projects, and the admin framework/IAM pages render
  real (mock) data with working navigation, but most actions (create, edit,
  delete, report building) are visual only — buttons are present, handlers
  are not wired up yet.
- The Reports page is a placeholder.
- The OTP flow's "send code" step returns the code on-screen only because
  `USE_MOCKS=true`; wire it to a real SMS gateway on the backend before
  removing that banner.
- No automated tests yet.

## Environment variables

See `.env.local.example` for the full list (NextAuth secret, Entra/Google
credentials, `BACKEND_API_URL`, `USE_MOCKS`, `NEXT_PUBLIC_ENABLE_MOCK_AUTH`).
