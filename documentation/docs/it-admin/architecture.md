# Platform architecture

The platform is several applications sharing **one sign-in** and **one network**, behind **one gateway**.

```mermaid
flowchart TB
    U[Browser / phone] --> G[Gateway nginx: routes by subdomain]
    G -->|app.| FE[Frontend: Next.js]
    G -->|app. /meapi/| API[API: Spring Boot]
    G -->|auth.| KC[Keycloak]
    G -->|formbuilder. kc. ee.| KB[KoboToolbox: KPI, OpenRosa, Enketo]
    G -->|app. /guides/| DOC[Documentation site]
    FE -->|server-side| API
    FE -.-> KC
    API --> DB[(medb: PostGIS 18)]
    KC --> DB
    API -->|admin REST| KC
    API -->|private API, service token| KB
    KB --> KDB[(Kobo's own Postgres, Mongo, Redis)]
    PIPE[kobo_pipeline + scheduler] --> DB
    PIPE -->|API key| KB
```

## Components

| Component | Technology | Role |
|---|---|---|
| **Gateway** (`me-proxy`) | nginx | the single front door: routes `app.`, `auth.`, `formbuilder.`, `kc.`, `ee.` by hostname, and `/meapi/` and `/guides/` on `app.` by path; themes Enketo; hands KPI's login to Keycloak |
| **Frontend** (`me-ui`) | Next.js 16, React 19, MUI | dashboards, framework and IAM admin, forms. Every call to the API goes through its server-side BFF; the browser never calls the API directly |
| **API** (`meapi`) | Spring Boot, Java 21 | the M&E framework (programs, projects, KPIs, outcomes), access control, provisioning, emails. A resource server for Keycloak tokens |
| **Keycloak** | Keycloak 26 | identity: sign-in, SSO to institutions, sessions, password resets. Realm `iita`, themed |
| **Database** (`medb`) | PostGIS 18 | the platform's tables and Keycloak's database |
| **KoboToolbox** | 2.026.37 | **KPI** (form builder, data), **Enketo** (web forms), **OpenRosa** endpoint; own Postgres, Mongo, Redis |
| **Pipeline** (`kobo_pipeline_base`) | Python, pandas | dumps submissions, computes outcomes |
| **Scheduler** (`ofelia`) | Ofelia | runs the pipeline nightly |
| **Documentation** (`me-docs`) | Zensical (MkDocs) static site | this site |

## Identity and access

- **Keycloak owns identity**; **the database owns access** (roles, permissions, organisation, data scope).
- On every request the API validates the Keycloak token (issuer, audience `meapi`) and matches it to a user by the
  Keycloak subject, then by verified email; it builds the user's effective access from roles, overrides and assignments.
- **No self-registration.** Admins invite users; first sign-in activates them. An unknown user from a connected
  institution becomes an access request.
- **Provisioning is asynchronous.** Account changes are stored as tasks in the database (transactional outbox) and a
  worker applies them to Keycloak and to KoboToolbox, retrying with back-off, so nothing is lost if a system is down.
- **Emails** also go through an outbox and are sent after commit, with retries.

## Data flow

1. Forms are built in KPI; enumerators submit through Enketo or KoboCollect to the OpenRosa endpoint (`kc.`) using a
   personal **data-collector token** (KPI does not accept the SSO session for submissions).
2. The nightly **pipeline** writes dumps and outcomes straight to the platform's tables (no API calls).
3. The **API** serves dashboards from those tables, applying scope and privacy rules to every query.

## Network and ports

All containers share the `me-network`. In production only the gateway is published, on the loopback interface
(`127.0.0.1:8081`); the database, API, frontend and Keycloak are not reachable from outside.

| Container | Port | Published in production |
|---|---|---|
| `me-proxy` (gateway) | 80 | `127.0.0.1:8081` only |
| `me-ui` (frontend) | 3000 | no |
| `meapi` (API) | 5000, path `/meapi` | no |
| `keycloak` | 8080 | no |
| `medb` | 5432 | no |
| `me-docs` | 80 | no |
| `kobo-nginx` (Kobo front door) | 80 | no |
