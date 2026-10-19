# IITA Data Collection and M&E Platform — Frontend

Monitoring & Evaluation web app for the International Institute of Tropical Agriculture (IITA),
built with Next.js (App Router), MUI and NextAuth v5. It signs in through Keycloak and reads all
its data from the Spring Boot API.

## Getting started

The app needs Keycloak and the API, so run the stack from the repository root first
(`docker compose up -d`, see the root `CLAUDE.md` and `DEPLOYMENT.md`). Then, for development:

```bash
npm install
cp .env.local.example .env.local   # AUTH_SECRET (npx auth secret), AUTH_KEYCLOAK_*, BACKEND_API_URL
npm run dev
```

Open http://localhost:3000 (or http://app.me.test through the gateway). You are sent to
Keycloak's sign-in page; sign in with the API's `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`
super admin, or any user invited from Identity & Access.

## Authentication regression tests

Run `npm run test:auth` with Node.js 22.18 or later. These tests exercise the real Auth.js
cookie encryption and decoding for HTTP, HTTPS, and reverse-proxy URLs.

## Architecture

- **Route groups** — `src/app/(main)` (dashboards, GIS, forms, reports) and `src/app/(admin)`
  (M&E framework, identity & access) render through the same `AppShell`/`Sidebar`. There is no sign-in page:
  `/login` is a route handler that hands straight over to Keycloak, and refused sign-ins
  land on `/auth/error`.
- **Auth** — `src/auth.ts` configures NextAuth v5 with Keycloak (OIDC, PKCE). Keycloak shows
  the branded sign-in page and federates organisations' SSO; right after, the API turns the
  access token into the user's platform profile (`/auth/me`: roles, permissions, tenant) and
  refuses users it hasn't set up. The session JWT keeps Keycloak's tokens server-side;
  `session.user` only ever exposes the profile. Sign-out (`/api/auth/federated-logout`) also
  ends the Keycloak session.
- **Background token refresh** — `<SessionProvider refetchInterval={240}>` polls the session
  every 4 minutes; the `jwt` callback refreshes the Keycloak tokens (and the profile) shortly
  before they expire, and a failed refresh sends the user back to sign in.
- **BFF proxy** — `src/app/api/backend/[...path]/route.ts` handles every API call: it reads the
  access token from the encrypted session cookie, forwards the request to `BACKEND_API_URL` and
  streams the response back. Client code calls it through `src/lib/api-client.ts`
  (`apiGet`/`apiMutate`), never the API directly.
- **App launcher** — the waffle menu in the top bar lists the platform's apps (dashboards,
  forms, the FormBuilder, account), filtered by permission; `/` sends each user to their home.
- **Theme** — `src/lib/theme/theme.ts` defines the IITA palette (navy `#07162a`, orange
  `#f26522`) as a light/dark MUI theme pair.
- **Permissions** — `src/lib/permissions.tsx` (`hasPermission`, `usePermissions()`,
  `<Can permission>`, `filterMenuByPermission`). Permission strings are `resource:action`
  with `"*"` and namespace (`"admin:*"`) wildcards; they come from the API's `/auth/me`.

## Environment variables

See `.env.local.example` (`AUTH_SECRET`, `AUTH_URL`, `AUTH_KEYCLOAK_*`, `BACKEND_API_URL`,
`KOBO_URL`, `GEONAMES_USERNAME`). In Docker, Compose sets the Keycloak and API settings.
