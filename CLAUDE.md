# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview
Multi-stack Monitoring & Evaluation (M&E) platform for IITA. A Spring Boot API manages the M&E framework (programs, projects, indicators/KPIs, activities, outcomes) and identity; a Next.js app provides the dashboards and framework/IAM admin UI; a Python pipeline lands KoboToolbox survey submissions in a shared PostGIS database and computes KPI outcomes from them.

| Dir | Stack | Status |
|---|---|---|
| `backend/` | Spring Boot 4, Java 21, Maven wrapper, PostGIS 18 | Active |
| `frontend/` | Next.js 16 (App Router), React 19, MUI 9, NextAuth v5 beta. **No Tailwind.** | App shell on mock data |
| `data_ingester/app/` | Python 3.11+, psycopg 3, plain SQL migrations | Reference implementation of the pipeline, runs on synthetic data |
| `kobo_pipeline/` | Python 3.11+, pandas, psycopg 3, `.venv` | Production Kobo → corev2 pipeline (dump to `me.data_log`, extract to `me.kpi_outcome`) |

Each sub-project is built and run independently from its own directory; there is no root build.

## Commands

### Frontend (`cd frontend`)
- `npm install`, then `cp .env.local.example .env.local` (generate `NEXTAUTH_SECRET` with `npx auth secret`)
- `npm run dev` (http://localhost:3000) · `npm run build` · `npm run lint`
- No test suite yet.
- Sign-in uses the Spring Boot API by default (`BACKEND_API_URL`, `USE_MOCKS` unset/false); log in with the backend's `APP_DEFAULT_USERNAME`/`APP_DEFAULT_PASSWORD` super admin. Demo logins only with `USE_MOCKS=true`: `admin@iita.org` / `program.admin@iita.org` / `me.officer@iita.org`, password `Passw0rd!`; OTP ID `254712345678`.
- **Before writing Next.js code, read `frontend/AGENTS.md`**: Next 16 has breaking changes vs. training data; consult `frontend/node_modules/next/dist/docs/`. (e.g. middleware is `src/proxy.ts`, not `middleware.ts`.)

### Backend (`cd backend`)
- Config comes from env vars (see `backend/.env.example`; `docker-compose.yml` reads `.env.local`).
- DB only: `docker compose up -d medb` (PostGIS on :5432, data in `volumes/pg_data`). `spring-boot-docker-compose` is on the classpath, so `./mvnw spring-boot:run` also starts compose services automatically.
- Run: `./mvnw spring-boot:run` → http://localhost:5000/meapi (port `SPRING_SERVER_PORT`, context path `/meapi`); Swagger UI via springdoc.
- Build: `./mvnw package` (`-DskipTests` to skip) · Full stack in Docker: `docker compose up --build`
- Tests: `./mvnw test` · single test: `./mvnw test -Dtest=ClassName#method`

### Kobo pipeline (`cd kobo_pipeline`)
- Setup: `python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'`; `cp .env.example .env` (`PG_DSN`, `KOBO_TOKEN`, `KOBO_SERVER`). Needs the backend to have created the `me` schema.
- `.venv/bin/python -m kobo_pipeline dump|extract|run [--project CODE] [--dry-run] [--csv FILE]`
- Tests: `.venv/bin/python -m pytest -q` · single: `.venv/bin/python -m pytest -q tests/test_extract.py::test_sum_and_average_and_latest`
- `kobo_pipeline/README.md` documents the ProjectKpi config keys the pipeline reads (block/value/disaggregator/admin/filter mappings and optional `dataSourceConfig` keys).

### Data ingester (`cd data_ingester/app`)
- Setup: `python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'`; `export PG_DSN=postgresql://localhost/<db>`; `export PY=.venv/bin/python`. Needs `psql` on PATH.
- `make help` lists all targets. Stage order matters: `migrate → seed → seed-access → seed-publications → synth → ingest → quality → demo-targets → engine [PERIOD=2025] → snapshot`.
- `make demo-reset` drops/recreates the DB and runs the full chain plus tests.
- Tests: `make test` (runs against `PG_DSN`, needs a populated DB) · single: `$PY -m pytest -q tests/acceptance/test_d5_engine.py::test_name`
- Real Kobo: `make kobo-sync` (needs `KOBO_TOKEN`), `make kobo-push` (REST-service receiver), `make kobo-promote`.
- `data_ingester/SSV Pipeline Standalone Runbook.md` documents each stage with expected output and verification SQL.
- Makefile targets `api`, `api-test`, `dashboard` refer to `api/` and `dashboard/` dirs not present in this copy.

## Architecture

### Backend (`com.foxcraft.meapi`)
- Two feature packages, each layered `api|web` (controllers) → `service` → `repository`, with `model|domain`, `dto`, `mapper` (MapStruct):
  - `auth/` — users, roles, `AppEntity` (organisational hierarchy; parent entity is IITA from `app.parent-entity`), JWT access + refresh tokens (`auth/config/JwtTokenProvider`, `JwtAuthenticationFilter`, `WebSecurityConfigurer`), password-reset/registration via Spring events + `messaging/MailService`. `DataInitializer` seeds the super-admin from `APP_DEFAULT_*`.
  - `core/` — the M&E framework: `Program` → `Project` → `Activity`, `Indicator` with baselines/targets/outcomes, disaggregations, activity and indicator reports; `IndicatorAggregationService` rolls values up.
- Entities extend `lib/AbstractEntity` (UUIDv7 id generated by Hibernate `@UuidGenerator(style = VERSION_7)`; no DB default, because Hibernate copies a PK's column definition to the FK columns referencing it. Non-JPA writers such as the Kobo pipeline insert `id = uuidv7()` explicitly, which requires Postgres 18) → `lib/AuditableEntity` (JPA auditing via `AuditorAwareImpl`).
- Schema is managed by Hibernate `ddl-auto: update`; Liquibase changelogs exist in `src/main/resources/db/changelog` but Liquibase is **disabled**.
- Spatial columns use `hibernate-spatial` + JTS, serialised as GeoJSON (`jackson-datatype-jts`).
- Errors go through `auth/exception/GlobalExceptionHandler` (`AccessDeniedException` → 403).
- **Sign-in & provisioning**: no self-registration.
  - Admins create users (`POST /users`, `authProviders` = PASSWORD/GOOGLE/MICROSOFT_ENTRA). They are ACTIVE at once and receive an IITA-branded invitation (`messaging/EmailTemplates`) naming their role(s) and entity; PASSWORD users get a temporary password and `setPassword=true`.
  - A user can have several sign-in providers (`UserIdentity`, table `app_user_identity`).
  - `POST /auth/social {provider, idToken}` verifies the Google/Entra id_token (`auth/sso/IdTokenVerifier`, needs `GOOGLE_CLIENT_ID` / `AZURE_AD_TENANT_ID` + `AZURE_AD_CLIENT_ID`), then matches the user by provider subject, else by email, links the provider and fills empty profile fields.
  - An unknown email becomes a `Status.ACCESS_REQUEST` user (no tenant, no roles), `APP_ACCESS_REQUEST_EMAILS` is emailed, and the call returns 403 `{error: "ACCOUNT_NOT_PROVISIONED", message}`. Admins approve by setting entity + roles and `PUT /users/{id}/activate`, which emails the user.
- **Emails** go through a transactional outbox, never straight to SMTP: `messaging/AccountEmails` builds each account email and `messaging/outbox/EmailOutboxService.enqueue` stores it in `app_email_outbox` inside the transaction making the change. `EmailOutboxWorker` sends it after commit (`@Async`, executor in `config/AsyncConfig`) and every `APP_EMAIL_OUTBOX_POLL` (default 30s), claiming rows with `FOR UPDATE SKIP LOCKED`; failures retry with backoff (1m, 5m, 15m, 1h) and end FAILED. Bodies (which can hold temporary passwords) are cleared once sent or failed. Admins see an invitation's state (`GET /users/invitation-status`) and can `POST /users/{id}/resend-invitation`. `MailService.send` is the only SMTP call and also checks the connection at startup.
- **Access control** (`auth/access/`): DB-driven RBAC + tenancy, all `/v2/**` routes require a JWT.
  - `Permission` catalog (`PermissionCatalog`, `resource:action` codes matching the frontend's, `*`/`ns:*` wildcards, `:own` variants = only records whose `createdBy` is the caller) and `Role`s carrying default permissions plus a policy: `DataScope` (GLOBAL/TENANT/PROGRAM/PROJECT) and privacy flags `publishedOnly` (approved outcomes only), `donorKpisOnly` (`Kpi.donorRelevant`), `aggregatesOnly` (total rows, no admin1, no data logs). Built-in roles are defined in `RoleDefaults` (from the access matrix) and seeded by `RoleSeeder` only when missing, so admin edits survive restarts (`POST /roles/{id}/reset` restores defaults).
  - Users get per-user overrides (granted/revoked permissions, scope/flag overrides) and "own" program/project assignments; `EffectiveAccess` combines them, `UserPrincipal` carries the result (rebuilt per request).
  - Tenants (`AppEntity`) form a tree under the root (IITA); a user sees their tenant's subtree. corev2 `Program`/`Project` have `ownerEntityId`; `Project.linkedEntityIds` (`me.project_entity`) links partner/donor tenants. `ScopeResolver` (plain SQL) turns tenant + scope into visible project/program ids; `AccessService` (bean `access`) caches the resulting `AccessScope` per request.
  - Enforcement: controllers use `@PreAuthorize("@access.has('…')")`; services call `access.requireProject/requireRow/requireTenant/requireEditable` and AND `CoreV2Specifications.visibleOutcomes/visibleMeasurements/...` into every query. `data:sensitive:view` is needed for row-level data (`DataLog.data` is masked otherwise; breakdowns of `Kpi.sensitive` KPIs are hidden). Callers can only grant roles/permissions they hold (`AccessService.requireGrantable`).
  - Outcome workflow: UNVERIFIED → verified (`outcomes:validate`, `/verify`) → approved/published (`outcomes:approve`, `/approve`, sets `approvedBy/approvedDate`; the status enum is unchanged for the Kobo pipeline).
- Dashboard trends: `POST /v2/dashboard/trends {kpiIds, filter: OutcomeFilter, granularity: YEARS|QUARTERS}` (`TrendService`) returns per KPI a baseline and one point per year or quarter (value, target, progress, variance, onTrack). One grouped query each for outcomes and targets (same filter/access scope as `/metrics`, totals only unless a disaggregate is given), rolled up with the KPI's method (sum; LATEST = last period's snapshot; averages weighted by outcome count); progress/variance come from the aggregates via `TrendCalculator.progress/variance`. The baseline is each cell's latest, ignoring the period filter.
- `KpiStatus.of(value, target)` is the one status rule (ON_TRACK ≥ target, AT_RISK ≥ 80%, OFF_TRACK, NO_TARGET); trend points carry it. `GET /v2/dashboard/project-summaries?programId=&projectId=&year=` gives project cards/headers (KPI ids, years, status counts, overall status = worst KPI with a target). `GET /v2/dashboard/program-summaries[?year=]` gives the institutional dashboard's program cards (projects, KPIs, years with data, KPI status counts for the year or each KPI's latest year), computed per program from its own outcomes.
- Project activities (`corev2/model/Activity`, `me.activity`): budget, actual spend, % done and status per activity. Project progress is the budget-weighted progress of its non-cancelled activities (plain average when none has a budget); earned value = budget × % done is the expense the progress justifies, compared with spend (`ActivityService.summarize`). Endpoints: `/v2/projects/{id}/activities[/summary]`, `/v2/projects/activity-summaries?ids=`, `/v2/activities/{id}`; writes need `projects:edit` (or `projects:edit:own` for activities the caller created).
- `corev2/` is the v2 M&E framework (spec: `corev2/CLAUDE.md`), coexisting with v1 `core/`. Its tables live in the Postgres `me` schema (the Kobo pipeline's write target), routes are under `/v2/...`, and JPA entity names (`V2Kpi`, …), Spring bean names (`v2…`) and mapper impls (`V2*Impl`) are prefixed to avoid clashing with v1 classes of the same simple name. Outcomes, targets and baselines share `KpiMeasurement`; an empty `disaggregate` (`{}`) is the total row and dashboard metrics aggregate totals only unless a disaggregate is requested. `CoreV2Seeder` seeds from `resources/seed/corev2/*.csv` into empty tables (`app.seed.corev2`, off in the prod profile).
- The test class lives in package `com.foxcraft.meapi` while the app is `com.foxcraft.meapi` (leftover from the `meapi` artifact name), so `@SpringBootTest` needs an explicit `classes=` or the test moved.

### Frontend (`frontend/src`)
- Route groups `app/(main)` (dashboards, programs, projects, reports — has the top filter bar) and `app/(admin)` (M&E framework + IAM — no filter bar) share `components/layout/AppShell` + `Sidebar`. `/login` is outside both. `src/proxy.ts` redirects unauthenticated users to `/login`.
- Auth (`src/auth.ts`): NextAuth v5 with Entra ID, Google, email/password and ID+OTP; all converge on one JWT (`accessToken`, `refreshToken`, `accessTokenExpires`, `profile`). `session.user` exposes only the profile (roles, permissions, `entity`, `policy`, `setPassword`) — never tokens. Tokens refresh in the `jwt` callback (polled every 240s by `SessionProvider`), which also takes the backend's current profile; `useSession().update()` reloads it from `/auth/me`. Google/Entra sign-in forwards `account.id_token` to `POST /auth/social`; backend refusals (e.g. `ACCOUNT_NOT_PROVISIONED`) reach the login page as `?error=<code>` (SSO) or `signIn().code` (password), with messages in `lib/auth-errors.ts`. `src/proxy.ts` sends users with `setPassword` to `/account/password` until they replace their temporary password.
- BFF: every backend call goes through `app/api/backend/[...path]/route.ts`, which reads the token server-side and forwards to `BACKEND_API_URL` (error bodies passed through). A few legacy dashboard paths (`getMockApiResponse` in `lib/mocks/fixtures.ts`) are still served from fixtures. Client code uses `lib/api-client.ts` (`apiGet`/`apiMutate`, throwing `ApiError` with the backend's message) — never call the backend directly from the browser.
- `lib/backend/backend-client.ts` is the only seam to the identity backend; it maps the backend's `LoginResponse` to `BackendAuthResult`. `USE_MOCKS=true` serves `lib/mocks/*` (users, in-memory auth) instead; flipping it must require no caller changes.
- Admin data (IAM and M&E framework) is fetched with TanStack Query (`@tanstack/react-query`, provider `lib/query/client.tsx`): hooks in `lib/iam/queries.ts` and `lib/framework/queries.ts` wrap `lib/iam/api.ts` / `lib/framework/api.ts`, query keys come from `lib/query/keys.ts` (hierarchical, so a mutation invalidates a branch), and mutations use `lib/query/mutation.ts` `useApiMutation` (invalidate + toast; `silentError` when a dialog shows the error inline). Read hooks accept `select` to derive per-component shapes (rows, lookups, options) from one cache entry — e.g. `useEntityTree({ select: entityNames })`. Dialogs mount per open (keyed) and initialise state from props; the React compiler lint forbids setState in effects.
- IAM admin (`app/(admin)/admin/iam/{users,roles,entities}`, `components/iam/*`): invite users (entity, roles, sign-in methods), approve access requests, edit a user's roles/scope/privacy overrides/extra or removed permissions/program-project assignments (`UserAccessDialog`), manage roles (`RoleFormDialog` + `PermissionPicker`) and the entity tree; toasts via `lib/notify.tsx`.
- Dashboards run on the API (`lib/dashboard/queries.ts`; shared helpers in `components/kpi/kpi-format.ts`, `YearSelect`): institution (`InstitutionKpiOverview`: all KPIs' trends + `useProgramSummaries`) → program (`ProgramKpiView`: `/v2/programs/{id}`, the program's linked KPIs, trends with `programId`, project cards from `useProjectSummaries({programId})`) → project (`ProjectKpiView`: `useProjectSummaries({programId, projectId})` for its KPI ids, trends with both ids, a by-sex split via `disaggregate` filters, source-data panel from `/v2/data-logs` for `data:view` users). Each level uses its own outcomes, never sums of the level below. `useKpiTrends` wraps the trends POST as a query.
- Framework admin (`app/(admin)/admin/framework/{kpis,programs,projects}`, `components/framework/*`) runs on `/v2`: KPIs, programs (+ their linked KPIs), projects (+ currency, owner and partner/donor entities). `projects/[projectId]` shows the project's progress summary, Activities and Indicators (ProjectKpis with their Kobo block/value/disaggregation config).
- Permissions (`lib/permissions.tsx`): `resource:action` strings with `*` / `ns:*` wildcards; `hasPermission`, `usePermissions()`, `<Can permission>`, `filterMenuByPermission` (sidebar from `lib/constants/menu.ts`).
- Theme: `lib/theme/theme.ts` — IITA palette (navy `#07162a`, orange `#f26522`) with light/dark modes.
- `(main)/programs` and `(main)/projects` (lists + detail, `components/programs/*`, `components/projects/*`) run on the API: program summaries (with `projectIds`), project summaries (with `programIds`; `projectIds=` for a page of a list), activity summaries (program progress = mean of its projects' activity progress, since budgets can differ in currency) and KPI trends. Project detail reuses the framework's `ProjectProgressSummary` and `ProjectActivitiesSection`. Reports is still a placeholder.
- GIS page (`app/(main)/gis`, `components/gis`): react-leaflet map loaded with `next/dynamic` `ssr: false` (`GisView` → `GisMap`). Data logs render as MVT points (custom canvas `GridLayer` decoding `/v2/data-logs/tiles`) or clusters (GeoJSON from `/v2/data-logs/geojson` + supercluster), coloured by program (`map-config.ts`: basemaps, overlays, palette, `glass` overlay style). `AppShell`'s content area is a flex column so the map (`flex: 1`) fills the space between the top bar and the footer. The BFF streams non-JSON bodies (tiles) through untouched.
- The backend's `/v2/**` routes require a backend-issued JWT, so pages calling them only work with `USE_MOCKS=false`. Roles are backend-defined strings (`SUPER_ADMIN`, `ADMIN`, `PROGRAM_LEADER`, `MEL_STAFF`, …); menu items gate on backend permission codes (`lib/constants/menu.ts`).

### Kobo pipeline (`kobo_pipeline`)
- Writes straight to the backend's corev2 tables with psycopg (no ORM, no API calls); `db.py` holds all SQL and must track the Hibernate-generated columns of `me.data_log`, `me.project_kpi`, `me.kpi_target_baseline`, `me.kpi_outcome`. Inserts set `deleted = false` and audit columns explicitly (the backend's defaults are Java-side only); reads skip rows with `deleted_date` set.
- `dump` stores one `data_log` per project asset, atomically per project. `extract` reads the latest dump per asset (by uuidv7 id), builds outcomes in pandas (`extract.py`), adds trends (`trends.py`, must stay in step with backend `TrendCalculator`), then in one transaction deletes earlier UNVERIFIED rows that have a `dataset_id` and inserts new ones, skipping cells that already have a verified or manual outcome.

### Data pipeline (`data_ingester/app`)
- Postgres schemas created by numbered SQL files in `db/migrations/` (`org`, `kobo`, `pub`, `feed`, `kpi`, `auth`, `ssv` views, `mart`, …); no ORM. New schema changes = a new numbered migration.
- Flow: Kobo submissions land raw in `kobo.submission` (jsonb `data` never edited; generated "spine" columns extract consent/admin areas/respondent key) → canonical views `ssv.v_*` generated from `forms/crosswalk.csv` (canonical variable ↔ Kobo path) via `make views` → quality rules (`me_platform/quality`) write `kpi.finding` → engine (`me_platform/engine`) writes `kpi.kpi_value`, program results, contributions, alerts.
- Other inputs: register feeds (`me_platform/ingest/feeds` → `feed.*`) and Web of Science publications (`ingest/wos` → `pub.*`).
- `me_platform/__main__.py` is the CLI entry (`python -m me_platform <cmd>`); `me_platform/db.py` resolves `PG_DSN`.
- `forms/` holds XLSForm templates and the block library for Kobo forms.
- This pipeline writes to its own schemas; the Spring backend's JPA tables live in the same PostGIS DB but are managed separately.
    