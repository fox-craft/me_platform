# Enterprise SSO (Keycloak) + KoboToolbox data collection: implementation plan

Status: proposal · Scope: `backend/`, `frontend/`, `nginx/`, `docker-compose.yml`, new `keycloak/`, `me_data` (kobo-docker fork) + forks of `kpi` and `enketo-express`.

## 0. Target architecture

```
                          ┌───────────────────────── gateway (nginx, TLS) ─────────────────────────┐
 browser / ODK Collect ──▶│ app.<domain>   auth.<domain>   kf.<domain>   kc.<domain>   ee.<domain> │
                          └──────┬──────────────┬──────────────┬─────────────┬─────────────┬───────┘
                                 │              │              └──────┬──────┘             │
                          Next.js (BFF)     Keycloak            kobo nginx → kpi        enketo-express
                                 │ Bearer JWT    │  ▲  brokers to           ▲ OIDC (allauth)   │ kpi session
                                 ▼              │  └ Entra ID / Google     │                  │ cookie (.domain)
                          Spring Boot API ──────┘ JWKS                     │
                           (RBAC, tenancy,  ── Admin REST (users, roles) ─▶ Keycloak
                            M&E engine)     ── KPI REST (users, asset permissions) ─▶ kpi
                                 │
                          PostGIS (medb): public.* (app + corev2), keycloak DB
                                 ▲
                          kobo_pipeline (Kobo → data_log → kpi_outcome), unchanged
```

| Data / responsibility | Lives in | Evaluated by |
|---|---|---|
| Identity, password, MFA, email, coarse (global) roles | Keycloak (roles federated from Entra/Google where possible) | Keycloak at login |
| Tenant (`tenant_id` = `AppEntity` id) | Keycloak user attribute → JWT claim | Spring Boot (and Next.js via `/auth/me`) |
| Permission catalog, role→permission defaults, per-user overrides, scope, privacy flags, program/project assignments, approval workflow | Spring Boot DB (unchanged: `RoleDefaults`, `EffectiveAccess`, `AccessService`) | Spring Boot `SecurityFilterChain` + `@access.has(...)` |
| Dashboard UI feature visibility | Spring Boot → `/auth/me` (permissions) | Next.js (`lib/permissions.tsx`, unchanged) |
| Kobo form & submission permissions | KPI Django DB | KPI/Enketo, **written by Spring Boot** (sync) |

### Decisions this plan makes (confirm or change before starting)

1. **Keycloak role names = backend role names, without a `ROLE_` prefix.** Spring adds `ROLE_` itself (`UserPrincipal.create`). Naming them `ROLE_ADMIN` in Keycloak would produce `ROLE_ROLE_ADMIN`. Your requested roles map as in §2.3.
2. **Keycloak owns *who has which role*; Spring Boot owns *what a role may do*.** The IAM admin UI keeps working, but role/tenant assignments are written through to Keycloak's Admin API instead of only to `app_user_role`.
3. **Hard cutover, no dual-token period.** The BFF (`app/api/backend/[...path]/route.ts`) is the only API client, so backend and frontend switch together; users sign in again once.
4. **Spring Boot is the source of truth for Kobo permissions on project-linked assets.** The sync replaces the permission assignments of those assets (KPI's bulk endpoint replaces, it doesn't merge). Manual sharing done inside Kobo on those assets will be overwritten.
5. **Only kpi and enketo share a parent-domain cookie** (`SESSION_COOKIE_DOMAIN=.<domain>`), because Enketo authenticates through kpi's session. SSO across apps comes from the Keycloak session, not from shared cookies; NextAuth and Keycloak cookies stay host-only.
6. **Dev domains use `*.me.test`, not `*.me.local`.** `.local` goes through mDNS on macOS (multi-second lookups, flaky). `.test` is reserved for exactly this.
7. **The gateway is the only *edge* proxy.** kobo-docker's own nginx stays as an internal upstream (it speaks uwsgi to kpi and serves its static files); it gets no host ports and no TLS. Reimplementing its config in the gateway would buy nothing and diverge from upstream.

---

## Phase 0: Preparation

1. **Restore the kobo-docker submodule.** Commit `90f3a04` deleted the `me_data` gitlink (the folder wasn't checked out), so `.gitmodules` now points at nothing:
   ```sh
   git submodule add -f https://github.com/fox-craft/kobo-docker.git me_data
   git -C me_data checkout <pinned upstream tag, e.g. the 2.0xx release your kpi fork targets>
   ```
2. **Fork** `kobotoolbox/kpi` → `fox-craft/kpi` and `kobotoolbox/enketo-express` → `fox-craft/enketo-express`. Branch `iita/main` off the *same release tag* kobo-docker pins. Keep Amilen changes in new modules (a Django app `kobo_sso`, a theme folder) so upstream rebases stay mechanical.
3. **CI images:** a GitHub Actions workflow per fork (and for `backend`, `frontend`, `keycloak`, `kobo_pipeline`) building and pushing to GHCR (`ghcr.io/fox-craft/<name>:<git-sha>` + release tags). Production (Portainer) pulls images; it never builds.
4. **Domains:** pick the base domain. This plan uses `app.`, `auth.`, `kf.` (kpi: form builder/"forms"), `kc.` (OpenRosa endpoint ODK/KoboCollect points at), `ee.` (Enketo). If you prefer `forms.` for kpi, substitute everywhere, including kobo-install's `KOBOFORM_SUBDOMAIN`.
5. **Repo layout additions:**
   ```
   keycloak/
     Dockerfile                      # prod image: theme baked in, `kc.sh build`
     realm/iita-realm.json           # initial import (dev) / keycloak-config-cli input (all envs)
     themes/enterprise-theme/{login,email,account}/...
   gateway/                          # replaces nginx/
     nginx.conf
     conf.d/{app,auth,kobo}.conf.template
     certs/ (dev, git-ignored)
   compose.yaml  compose.dev.yaml  compose.prod.yaml
   docs/plans/enterprise-sso-and-kobo.md
   ```

---

## Phase 1: Gateway and Compose topology

### 1.1 Split compose

- `compose.yaml`: services with no host ports, attached to networks `edge` (gateway ↔ app, keycloak, kobo nginx) and `internal` (medb ↔ meapi, keycloak, kobo_pipeline).
- `compose.dev.yaml`: `build:` contexts, `keycloak start-dev`, mkcert certs, host ports for debugging (5432, 5000, 3000), `extra_hosts`/aliases.
- `compose.prod.yaml`: `image: ghcr.io/...:${TAG}`, certbot, only gateway publishes `80`/`443`.

Today `medb` publishes `5432`, `meapi` `5000` and `frontend` `3000` on the host. Those move to the dev override only.

### 1.2 Gateway service

```yaml
gateway:
  image: nginx:1.29-alpine
  ports: ["80:80", "443:443"]
  environment:
    BASE_DOMAIN: ${BASE_DOMAIN}            # me.test in dev
  volumes:
    - ./gateway/nginx.conf:/etc/nginx/nginx.conf:ro
    - ./gateway/conf.d:/etc/nginx/templates:ro     # envsubst'd into conf.d at start
    - ${CERTS_DIR:-./gateway/certs}:/etc/nginx/certs:ro
    - certbot-webroot:/var/www/certbot:ro
  networks:
    edge:
      aliases:                                     # containers reach the public hostnames through the gateway,
        - app.${BASE_DOMAIN}                       # so issuer URLs are identical inside and outside Docker
        - auth.${BASE_DOMAIN}
        - kf.${BASE_DOMAIN}
        - kc.${BASE_DOMAIN}
        - ee.${BASE_DOMAIN}
```

The aliases solve the classic OIDC "issuer mismatch" problem: NextAuth (server side) and Django allauth call `https://auth.<domain>/realms/iita/...`, the same URL the browser sees, and Keycloak issues tokens with that same `iss`.

### 1.3 Server blocks (`gateway/conf.d/*.conf.template`)

Common to every block: `listen 443 ssl; http2 on;`, HSTS, and
```nginx
proxy_set_header Host              $host;
proxy_set_header X-Forwarded-Proto https;
proxy_set_header X-Forwarded-Host  $host;
proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
proxy_buffer_size 128k; proxy_buffers 8 256k; large_client_header_buffers 4 32k;  # big OIDC cookies/headers
```
plus port 80 → 301 to https, except `/.well-known/acme-challenge/` (certbot webroot).

| Host | Upstream | Extra rules |
|---|---|---|
| `app.` | `frontend:3000` | `/meapi/` → `meapi:5000` **only if** something besides the BFF needs the API (Swagger, integrations); otherwise drop it. `Content-Security-Policy: frame-src https://ee.${BASE_DOMAIN} https://kf.${BASE_DOMAIN}` |
| `auth.` | `keycloak:8080` | Expose only `/realms/`, `/resources/`, `/js/`; `/admin/` allowed only from an IP allowlist/VPN (Keycloak's own recommendation) |
| `kf.`, `kc.` | `kobo_nginx:80` (kobo-docker's nginx) | `client_max_body_size 100m` (submissions with media) |
| `ee.` | `kobo_nginx:80` | `proxy_hide_header X-Frame-Options; proxy_hide_header Content-Security-Policy;` then `add_header Content-Security-Policy "frame-ancestors 'self' https://app.${BASE_DOMAIN}" always;` |

Hide the upstream CSP before adding yours: two CSP headers are *both* enforced, so an upstream `frame-ancestors 'none'` would still block the iframe.

App ↔ Enketo framing is same-site (same registrable domain), so kpi's `SameSite=Lax` session cookie is still sent inside the iframe. No `SameSite=None` is needed.

### 1.4 TLS

- **Dev:** `mkcert -install && mkcert -cert-file gateway/certs/tls.crt -key-file gateway/certs/tls.key "*.me.test"`; `/etc/hosts`: `127.0.0.1 app.me.test auth.me.test kf.me.test kc.me.test ee.me.test`. Containers that call `https://auth.me.test` must trust the mkcert CA: mount `$(mkcert -CAROOT)/rootCA.pem` and set `NODE_EXTRA_CA_CERTS` (frontend) and `SSL_CERT_FILE`/`REQUESTS_CA_BUNDLE` (kpi).
- **Prod:** `certbot/certbot` container, webroot challenge, one SAN cert for the five hosts (or a wildcard via DNS-01 if your DNS provider has a certbot plugin); renew with the existing ofelia scheduler (`certbot renew` + `nginx -s reload`).

**Done when:** `https://app.me.test` serves the frontend and `https://auth.me.test` serves Keycloak, both with valid certs, and `docker compose exec frontend wget -qO- https://auth.me.test/realms/master` works.

---

## Phase 2: Keycloak

### 2.1 Service and database

```yaml
keycloak:
  image: ghcr.io/fox-craft/keycloak:${TAG}     # dev: build ./keycloak, or quay.io/keycloak/keycloak:26.x + theme mount
  command: ["start", "--optimized"]            # dev: ["start-dev", "--import-realm"]
  environment:
    KC_DB: postgres
    KC_DB_URL: jdbc:postgresql://medb:5432/keycloak
    KC_DB_USERNAME: ${KC_DB_USERNAME}
    KC_DB_PASSWORD: ${KC_DB_PASSWORD}
    KC_HOSTNAME: https://auth.${BASE_DOMAIN}
    KC_HTTP_ENABLED: "true"                    # TLS ends at the gateway
    KC_PROXY_HEADERS: xforwarded
    KC_HEALTH_ENABLED: "true"
    KC_METRICS_ENABLED: "true"
    KC_BOOTSTRAP_ADMIN_USERNAME: ${KC_ADMIN_USER}      # first start only; replace with a real admin, then remove
    KC_BOOTSTRAP_ADMIN_PASSWORD: ${KC_ADMIN_PASSWORD}
  depends_on: { medb: { condition: service_healthy } }
  networks: [edge, internal]
```

- **Database:** a separate `keycloak` database (and role) in the existing PostGIS server. Docker init scripts only run on an empty data dir, so existing environments need a one-off `CREATE ROLE keycloak LOGIN PASSWORD '…'; CREATE DATABASE keycloak OWNER keycloak;`. Add it as `backend/docker/initdb/10-keycloak.sql` for fresh environments.
- **Prod image** (`keycloak/Dockerfile`):
  ```dockerfile
  FROM quay.io/keycloak/keycloak:26.4 AS builder
  ENV KC_DB=postgres KC_HEALTH_ENABLED=true KC_METRICS_ENABLED=true
  COPY themes/enterprise-theme /opt/keycloak/themes/enterprise-theme
  RUN /opt/keycloak/bin/kc.sh build
  FROM quay.io/keycloak/keycloak:26.4
  COPY --from=builder /opt/keycloak/ /opt/keycloak/
  ENTRYPOINT ["/opt/keycloak/bin/kc.sh"]
  ```
  (Pin to the newest 26.x/27.x release when you start.)

### 2.2 Realm as code

- Realm `iita`, exported to `keycloak/realm/iita-realm.json`; dev imports it with `--import-realm`.
- For every environment, apply changes idempotently with **keycloak-config-cli** (`adorsys/keycloak-config-cli`) as a one-shot compose service run on deploy. `--import-realm` skips realms that already exist, so it can't carry later changes. Secrets are injected through `$(env:VAR)` substitution, never committed.
- Realm settings: login with email; `registrationAllowed: false` (no self-registration, matching today's policy); brute-force detection on; access token lifespan 5 min, SSO idle 30 min / max 10 h (tune); admin + login events on, with retention; required OTP/WebAuthn for `SUPER_ADMIN`/`ADMIN` via a conditional authentication flow.

### 2.3 Realm roles

| Keycloak realm role | Backend role (`RoleDefaults`) | Meaning |
|---|---|---|
| `SUPER_ADMIN` | `SUPER_ADMIN` | Your **ROLE_ADMIN**: full systemic access, all tenants, Kobo superuser |
| `ADMIN` | `ADMIN` | Tenant admin: users, roles, tenants within their subtree |
| `MEAL_MANAGER` | **new**: replaces `MEL_STAFF` | Create M&E frameworks, design Kobo forms, view dashboards, validate/approve |
| `ENUMERATOR` | **new** | Submit data via Enketo/ODK Collect only, for assigned projects |
| `VIEWER` | **new** | Read-only dashboards |
| `SENIOR_MANAGEMENT`, `PROGRAM_LEADER`, `PROJECT_LEADER`, `DATA_MANAGER`, `PROJECT_DATA_OFFICER`, `RESEARCHER`, `PARTNER`, `DONOR` | unchanged | the "other roles", already in the access matrix |

- Add a `default-roles-iita` composite with **no** app roles. A federated user who has no mapped role signs in to Keycloak but is refused by the API (→ access request, §3.4), exactly as today.
- Composite roles are fine for convenience (e.g. `SUPER_ADMIN` ⊃ `ADMIN`), but the backend already treats `*` as everything, so this isn't required.

### 2.4 Client scope and token claims

Client scope `me-claims` (default scope of `me-web` and `kobo-kpi`):

| Mapper | Type | Claim | In tokens |
|---|---|---|---|
| roles | User Realm Role | `roles` (multivalued) | access, id |
| tenant | User Attribute `tenant_id` | `tenant_id` | access, id |
| audience | Audience → `meapi` | `aud` | access |

Keep tokens lean: no group lists, no permission lists (permissions are resolved by the backend). NextAuth stores the tokens in its own session cookie, and NextAuth v5 splits a cookie that grows past ~4 KB into several.

### 2.5 Clients

| Client | Type | Flows | Redirect / notes |
|---|---|---|---|
| `me-web` | confidential | standard flow + PKCE (S256) | `https://app.<d>/api/auth/callback/keycloak`; post-logout `https://app.<d>/login`; web origin `https://app.<d>` |
| `meapi` | confidential, **no flows** | none | Only an audience target |
| `meapi-admin` | confidential | service account only | Service-account roles from `realm-management`: `manage-users`, `view-users`, `query-groups`, `view-realm` (for role lookups) |
| `kobo-kpi` | confidential | standard flow | `https://kf.<d>/accounts/oidc/keycloak/login/callback/`; back-channel logout URL (phase 6.5) |

### 2.6 Identity brokering (Entra, Google): roles harvested from the institutional IdP

**Entra ID** (alias `entra`, type OpenID Connect v1.0):
- Discovery `https://login.microsoftonline.com/<tenant-id>/v2.0/.well-known/openid-configuration`, scopes `openid profile email`, "Trust email" on, sync mode **FORCE** (so attribute/role changes at Entra are re-applied on every login).
- In Entra, define **App Roles** on the Keycloak enterprise app (`ME.SuperAdmin`, `ME.Admin`, `ME.MealManager`, `ME.Enumerator`, `ME.Viewer`, …) and assign them to Entra security groups. Prefer App Roles over the `groups` claim: they arrive by name, not GUID, and avoid the 200-group overage, where Entra drops the claim.
- IdP mappers:
  - one **Claim to Role** mapper per role: claim `roles`, value `ME.MealManager` → realm role `MEAL_MANAGER`, and so on.
  - **Hardcoded Attribute** `tenant_id` = Amilen root `AppEntity` id (all Amilen staff land in the root tenant; admins narrow it in the IAM UI, which writes through to Keycloak).
  - **Username Template Importer** `${CLAIM.email}` (lowercase).
- Caveat: with FORCE sync, a mapper removes the role it manages when the claim is gone. Don't hand-assign in Keycloak a role that an Entra mapper also manages, or it'll vanish at the next login. Revocation takes effect at the user's next IdP login (and within the 5-minute access-token lifetime after the next refresh).

**Google** (alias `google`): consumer Google has no groups/roles to harvest. Restrict with `hd=<workspace domain>` if applicable. Roles for Google-federated users are assigned in the IAM UI (→ Keycloak). If you later need Workspace group harvesting, that's an extra Cloud Identity API integration, out of scope here.

**Changing institutional IdPs later** is then purely Keycloak config: add an IdP and its mappers. No app change.

**First broker login:** a custom flow for trusted IdPs (`entra`) that auto-links to an existing Keycloak user with the same verified email ("Detect existing broker user" + "Automatically set existing user"). Use the default (confirm-by-email) flow for `google`. Never auto-link on an IdP whose emails aren't verified (account-takeover risk).

**Local Keycloak accounts** (partners/donors without an institutional IdP): enabled, password policy + OTP. They replace today's backend password users.

**Later option:** Keycloak *Organizations* (KC 26+) can bind each partner organisation to its own IdP by email domain (identity-first login) and put an `organization` claim in the token. Worth adopting once partner tenants have their own IdPs; `tenant_id` as a user attribute is enough for v1.

### 2.7 Theme: `keycloak/themes/enterprise-theme`

```
enterprise-theme/
  login/
    theme.properties
    messages/messages_en.properties
    resources/css/iita.css
    resources/img/{logo.svg,background.jpg,favicon.ico}
  email/                     # Amilen-branded execute-actions / verify-email emails
    theme.properties
    html/  text/  messages/messages_en.properties
  account/theme.properties   # optional: parent=keycloak.v3, logo + colours
```

`login/theme.properties`:
```properties
parent=keycloak.v2
import=common/keycloak
# keep the parent's stylesheet, then layer ours on top
styles=css/styles.css css/iita.css
locales=en,fr
# kc.sh will serve resources from this theme first, then parent
meta=viewport==width=device-width,initial-scale=1
```

`resources/css/iita.css` sets PatternFly variables to the palette in `frontend/src/lib/theme/theme.ts` (navy `#07162a`, orange `#f26522`) plus the logo and background. `messages_en.properties` overrides `loginTitle`, `loginAccountTitle`, `identity-provider-login-label` and the IdP button labels ("Continue with Amilen Microsoft account").

Select it on the realm: `loginTheme: enterprise-theme`, `emailTheme: enterprise-theme`. `start-dev` disables theme caching, so CSS edits show on reload. Prod bakes the theme into the image.

**Done when:** you can sign in to `https://auth.me.test/realms/iita/account` with a local user and with Entra; an Entra user in the `ME.MealManager` group gets a token whose `roles` contains `MEAL_MANAGER` and whose `tenant_id` is Amilen's id (check it at jwt.io or with `kcadm.sh`).

---

## Phase 3: Spring Boot as an OAuth2 resource server

### 3.1 Dependencies (`backend/pom.xml`)

- add `spring-boot-starter-oauth2-resource-server`
- add `spring-boot-starter-oauth2-client` (client-credentials token for the Keycloak Admin API and nothing else)
- remove `jjwt-api`/`jjwt-impl`/`jjwt-jackson` and `spring-security-oauth2-jose` (pulled in by the starter) after cutover

### 3.2 Configuration (`application.yml`, `.env.example`)

```yaml
spring:
  security:
    oauth2:
      resourceserver:
        jwt:
          issuer-uri: ${KEYCLOAK_ISSUER_URI}        # https://auth.<d>/realms/iita  (checked against `iss`)
          jwk-set-uri: ${KEYCLOAK_JWK_SET_URI}      # http://keycloak:8080/realms/iita/protocol/openid-connect/certs (internal, no TLS hop)
          audiences: meapi
      client:
        registration:
          keycloak-admin:
            provider: keycloak
            client-id: meapi-admin
            client-secret: ${KEYCLOAK_ADMIN_CLIENT_SECRET}
            authorization-grant-type: client_credentials
        provider:
          keycloak:
            token-uri: http://keycloak:8080/realms/iita/protocol/openid-connect/token
app:
  keycloak:
    admin-base-url: http://keycloak:8080/admin/realms/iita
```

Remove `app.security.jwt.*`, `app.security.refresh.*`, `app.security.super-admin.password`, `app.auth.google|entra.*`.

### 3.3 Security filter chain (`auth/config/WebSecurityConfigurer`)

```java
http
    .cors(Customizer.withDefaults())
    .csrf(AbstractHttpConfigurer::disable)
    .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
    .authorizeHttpRequests(a -> a
        .requestMatchers("/actuator/health/**", "/v3/api-docs/**", "/swagger-ui/**").permitAll()
        .anyRequest().authenticated())
    .oauth2ResourceServer(o -> o
        .jwt(j -> j.jwtAuthenticationConverter(keycloakJwtConverter))
        .authenticationEntryPoint(unauthorizedHandler));
```

- Delete `JwtAuthenticationFilter`, `JwtTokenProvider`, `DaoAuthenticationProvider`/`AuthenticationManager` beans, `CustomUserDetailServiceImpl`, `BCryptPasswordEncoder` (unless kept for nothing else), `RefreshTokenRepository` and its table.
- CORS: replace `allowedOrigins("*")` with `https://app.${BASE_DOMAIN}` (the BFF calls server-to-server anyway).
- Lock down `/actuator/**` to `health`/`info` (currently all of it is public).

### 3.4 `KeycloakJwtConverter` + `UserProvisioningService` (new, `auth/sso/`)

The converter returns an `Authentication` whose principal is still a `UserPrincipal`. Everything downstream is untouched: `@CurrentUser`, `CurrentUserService`, `AccessService`, `EffectiveAccess`, `ScopeResolver`, `@PreAuthorize("@access.has(...)")`.

```java
@Component
@RequiredArgsConstructor
class KeycloakJwtConverter implements Converter<Jwt, AbstractAuthenticationToken> {
    private final UserProvisioningService provisioning;

    @Override
    public AbstractAuthenticationToken convert(Jwt jwt) {
        User user = provisioning.resolve(jwt);              // find/link/JIT-create + sync roles & tenant
        UserPrincipal principal = UserPrincipal.create(user);
        return new UsernamePasswordAuthenticationToken(principal, jwt, principal.getAuthorities());
    }
}
```

`UserProvisioningService.resolve(Jwt jwt)`, in one transaction:
1. Look up `UserIdentity(provider = KEYCLOAK, subject = jwt.sub)`.
2. Otherwise, if `email_verified`, find `User` by email and link a `KEYCLOAK` identity (this is how existing users migrate). The existing `/auth/social` link-by-email logic in `AuthService` moves here.
3. Otherwise create the user (names/email from the claims).
4. **Sync roles:** `tokenRoles = jwt.roles ∩ names in app_role`; if it differs from `user.roles`, update (write only on difference, so a normal request costs the same one user lookup as today's filter).
5. **Sync tenant:** if `tenant_id` is present and is an existing `AppEntity`, set `user.entity`; an unknown id → 403 with a clear message.
6. No recognised role → `Status.ACCESS_REQUEST`, enqueue the existing access-request email (once), throw `AccountAccessException` → 403 `{error: "ACCOUNT_NOT_PROVISIONED"}`. This is the same contract the frontend handles today (`lib/auth-errors.ts`).
7. A disabled/deactivated user → 403 `ACCOUNT_DISABLED`.
8. Update `lastLogin` at most once per session (`jwt.sid` changes), not per request.

Add `KEYCLOAK("keycloak", "Single sign-on")` to `AuthProvider`. `PASSWORD`, `GOOGLE`, `MICROSOFT_ENTRA` and `OTP` become history; `UserIdentity` rows of those providers can stay for audit.

### 3.5 Keycloak Admin API write-through (new `auth/sso/KeycloakAdminClient`)

`RestClient` with `OAuth2ClientHttpRequestInterceptor` (client registration `keycloak-admin`). This avoids the `keycloak-admin-client` jar and its RESTEasy/version coupling.

| Backend operation (existing endpoint) | Keycloak calls |
|---|---|
| `POST /users` (invite) | `POST /users` {username=email, email, firstName, lastName, enabled, attributes.tenant_id}; `POST /users/{id}/role-mappings/realm`; local-account users: `PUT /users/{id}/execute-actions-email` `[VERIFY_EMAIL, UPDATE_PASSWORD]` (client `me-web`, redirect to the app). SSO users get the existing Amilen invitation email, minus the temporary password |
| role changes (`UserAccessDialog`, approvals) | add/remove realm role mappings |
| tenant change | update `attributes.tenant_id` |
| `PUT /users/{id}/activate` / deactivate | `enabled` + `POST /users/{id}/logout` (kills sessions) |
| `POST /roles` (custom role) | `POST /roles` (realm role of the same name), so the role is assignable/mappable |
| `POST /users/{id}/resend-invitation` | re-send execute-actions email |

Call Keycloak **before** committing the DB change and fail the request if Keycloak refuses, so the admin sees the error immediately. The DB copy of roles is then refreshed from the token on the user's next request anyway (§3.4 step 4), so a later drift heals itself. Store the Keycloak user id as the `KEYCLOAK` `UserIdentity.subject`.

`DataInitializer`: stop creating a password super-admin. The realm import creates the first `SUPER_ADMIN` in Keycloak, and the backend creates its row on first request. `RoleSeeder` stays (it seeds permissions per role in the DB).

### 3.6 Endpoint changes (`auth/web/AuthController`)

- Keep `GET /auth/me`. It now also performs JIT provisioning on first call, which makes it the frontend's first call after sign-in.
- Remove `/auth/login`, `/auth/social`, `/auth/refresh`, `/auth/forgot-password`, `/auth/create-password`, `/auth/change-password`, `/auth/verify-user/**` (Keycloak does password reset/verification via its own emails, branded by the email theme).
- `messaging/AccountEmails`: drop temporary-password content; the outbox mechanism stays for invitations, access-request and activation emails.

### 3.7 RBAC catalog changes (`auth/access/RoleDefaults`, `PermissionCatalog`)

- New permissions: `forms:view`, `forms:design`, `forms:submit`, `forms:data` (view submissions in Kobo).
- New roles: `MEAL_MANAGER` (old `MEL_STAFF` permissions + `forms:*`), `ENUMERATOR` (`forms:view`, `forms:submit`; scope PROJECT; no dashboards), `VIEWER` (the `VIEW` set; scope TENANT; `publishedOnly=true`, **decide**).
- `DATA_MANAGER` += `forms:data`; `PROJECT_DATA_OFFICER` += `forms:submit`, `forms:data`.
- Rename `MEL_STAFF` → `MEAL_MANAGER` in existing DBs: `UPDATE app_role SET name = 'MEAL_MANAGER', display_name = 'MEAL Manager' WHERE name = 'MEL_STAFF';` (as a script next to `db/me-to-public.sql`, run once; `RoleSeeder` only adds missing roles).
- Mirror the new permission codes in the frontend's permission list/menus.

### 3.8 Tests

- Unit: `KeycloakJwtConverter`/`UserProvisioningService` with hand-built `Jwt`s (link by email, JIT create, role sync, unknown tenant, no roles → 403).
- Web: `@WebMvcTest` with `SecurityMockMvcRequestPostProcessors.jwt().jwt(j -> j.claim("roles", List.of("VIEWER")))` against a `/v2` endpoint for 200/403.
- Integration: Testcontainers Keycloak (`com.github.dasniko:testcontainers-keycloak`) importing `keycloak/realm/iita-realm.json`, obtaining a real token, calling `/auth/me`.
- Fix the existing test class package/`classes=` issue noted in `CLAUDE.md` while there.

**Done when:** `curl -H "Authorization: Bearer $(token for a VIEWER)" https://app.me.test/meapi/v2/...` returns 200 for reads and 403 for writes, and a token for a user with no roles returns 403 `ACCOUNT_NOT_PROVISIONED`.

---

## Phase 4: Next.js on Keycloak OIDC

Read `frontend/AGENTS.md` and `node_modules/next/dist/docs/` before changing code (Next 16).

### 4.1 `src/auth.ts`

- Providers: `Keycloak` (`next-auth/providers/keycloak`) configured from `AUTH_KEYCLOAK_ID`, `AUTH_KEYCLOAK_SECRET`, `AUTH_KEYCLOAK_ISSUER` (`https://auth.<d>/realms/iita`); checks `["pkce", "state"]`. Remove the `password`, `otp`, `google`, `microsoft-entra-id` providers. Keep `demo-sso`/mock credentials **only** under `USE_MOCKS=true`.
- `jwt` callback:
  - on sign-in: store `account.access_token`, `account.refresh_token`, `account.expires_at`, `account.id_token`; call `backendClient.me(access_token)`. On 403 `ACCOUNT_NOT_PROVISIONED`/`ACCOUNT_DISABLED`, end the sign-in with that code so `/login?error=<code>` shows the existing message from `lib/auth-errors.ts`.
  - on expiry: refresh against `${issuer}/protocol/openid-connect/token` (`grant_type=refresh_token`, client id/secret); on `invalid_grant` mark the session `error: "RefreshTokenError"` and force sign-in. Keep Keycloak's "Revoke refresh token" **off** (or serialise refreshes): the 240 s `SessionProvider` poll plus parallel tabs can race a rotated refresh token.
  - `trigger === "update"` keeps reloading the profile from `/auth/me` (unchanged).
- `session` callback: still exposes only the profile, never tokens (unchanged rule).
- Env: `AUTH_TRUST_HOST=true` behind the gateway; `AUTH_URL=https://app.<d>`; `NODE_EXTRA_CA_CERTS` in dev (§1.4).

### 4.2 Sign-in, sign-out, account

- `/login`: a single "Sign in" button → `signIn("keycloak")`, plus optional shortcuts `signIn("keycloak", undefined, { kc_idp_hint: "entra" })` / `"google"` that skip the Keycloak chooser. The branded Keycloak page handles everything else (local accounts, MFA, password reset). Mock-mode form stays under `NEXT_PUBLIC_ENABLE_MOCK_AUTH`.
- **Federated logout:** a route handler `app/api/auth/federated-logout/route.ts` reads the session JWT server-side, calls `signOut` and redirects to `${issuer}/protocol/openid-connect/logout?id_token_hint=…&post_logout_redirect_uri=https://app.<d>/login`. The user menu's "Sign out" points there. Without this, "sign out" leaves the Keycloak session alive and the next sign-in is silent.
- Remove `/account/password` and the `setPassword` redirect in `src/proxy.ts`. "Change password / MFA" links to the Keycloak account console (`https://auth.<d>/realms/iita/account`).

### 4.3 `lib/backend/backend-client.ts` and BFF

- Remove `login`, `loginWithProvider`, `refreshAccessToken` (refresh now talks to Keycloak in `auth.ts`); keep `me`.
- `app/api/backend/[...path]/route.ts`: unchanged, it already forwards `Authorization: Bearer <accessToken>` from the server-side session.
- `lib/mocks/*`: unchanged behind `USE_MOCKS` (the "flip without caller changes" rule holds).

### 4.4 IAM admin UI (`components/iam/*`)

- Invite dialog: replace `authProviders` checkboxes with "Sign-in method": *Institutional SSO (Microsoft)*, *Google*, *Platform account (email + password set via emailed link)*. The backend maps these to Keycloak actions (§3.5).
- Show a badge when a role is IdP-managed (from Entra), and disable removing it in the UI (it would return at the next login). The backend can expose this via a `managedBy` field read from Keycloak's federated identity links.
- Roles page: creating a custom role also creates the Keycloak realm role (backend does it); nothing else changes.

### 4.5 Data collection UI (new, phase 7 provides the API)

- Menu group "Data collection" in `lib/constants/menu.ts`, gated by `forms:*`.
  - **Forms** (`forms:view`): table of the project-linked Kobo assets the user can access (`GET /v2/forms`), with "Open form builder" (new tab to `https://kf.<d>/#/forms/<uid>`, needs `forms:design`) and "Collect data" (`forms:submit`).
  - **Collect**: embed Enketo (`https://ee.<d>/x/<enketo-id>`) in an iframe page `app/(main)/collect/[assetUid]`. Enketo is built for embedding; it works offline once loaded (installable).
- **Don't iframe the kpi form builder.** It's a full SPA with its own navigation/session and isn't designed for embedding; a new tab with SSO is seamless enough and avoids clickjacking exceptions on kf.

**Done when:** signing in at `https://app.me.test` goes through Keycloak (and on to Entra with the hint), dashboards load with the same permissions as before for a migrated user, sign-out ends the Keycloak session, and a role-less Entra user sees the "access requested" message.

---

## Phase 5: User migration and cutover

1. **Export** existing users: `app_user` (email, names, status, entity id, role names) → JSON.
2. **Import** into Keycloak via a one-off script (backend CLI runner `--migrate-users-to-keycloak`, using `KeycloakAdminClient`): create user, set `tenant_id`, assign realm roles; for `ACTIVE` users with a password identity, send `UPDATE_PASSWORD` + `VERIFY_EMAIL`. Store the Keycloak id as a `KEYCLOAK` `UserIdentity`.
   - Users who sign in with Entra need no password: the auto-link flow (§2.6) attaches their Entra identity on first login.
   - BCrypt hashes aren't importable into stock Keycloak. If forcing password resets is unacceptable, add a community bcrypt password-hash provider. Recommendation: force the reset; most Amilen staff will use Entra.
3. **Rehearse** on a copy of production data in a staging stack; diff effective permissions before/after for every user (`/auth/me` per user via token exchange or test tokens).
4. **Cutover window:** deploy Keycloak + realm → run import → deploy backend and frontend together → smoke tests (§9). Rollback = redeploy the previous backend/frontend images (the DB changes are additive except the role rename, which has an inverse script).
5. After two weeks: drop `password`, `set_password`, refresh-token table, and the old auth code.

---

## Phase 6: KoboToolbox SSO (forks)

### 6.1 kobo-docker fork (`me_data`)

- Point images at the forks: `ghcr.io/fox-craft/kpi:<tag>`, `ghcr.io/fox-craft/enketo-express:<tag>` (compose override file in the fork, e.g. `docker-compose.frontend.override.yml`).
- Remove host port publishing from kobo's nginx; attach it to the external `edge` network with alias `kobo_nginx`. Keep kobo's postgres/mongo/redis on kobo's private networks (kobo DBs stay separate from `medb`).
- Run kobo-install once to generate `kobo-env/` for the target domain (`kf`/`kc`/`ee` subdomains, `PUBLIC_REQUEST_SCHEME=https`, no Let's Encrypt in kobo: TLS is at the gateway). Keep `kobo-env/` out of git (secrets) and in Portainer/your secret store.
- Env for kpi: `SESSION_COOKIE_DOMAIN=.<domain>`, `SECURE_PROXY_SSL_HEADER`/`USE_X_FORWARDED_HOST` equivalents (kobo-install's `PUBLIC_REQUEST_SCHEME=https`), plus the new `KEYCLOAK_*` vars below.

### 6.2 kpi fork: Django app `kobo_sso`

Recent kpi releases already include django-allauth with the `openid_connect` provider (check `INSTALLED_APPS` in `kpi/settings/base.py` at your pinned tag; if absent, add `allauth.socialaccount.providers.openid_connect`). The fork adds:

1. **`manage.py configure_keycloak_sso`**: idempotently upserts the allauth `SocialApp` (provider `openid_connect`, `provider_id=keycloak`, client `kobo-kpi`, secret, `settings={"server_url": KEYCLOAK_ISSUER}`) from env vars. Run it in the kpi container's start script, so config is code rather than clicks in Django admin.
2. **`KeycloakSocialAccountAdapter`** (`SOCIALACCOUNT_ADAPTER`):
   - `SOCIALACCOUNT_AUTO_SIGNUP = True`, email trusted (Keycloak verified it).
   - `populate_user`: username from `preferred_username`/email local part, normalised to kpi's username rules (lowercase, `[a-z0-9_]`). This is the **Kobo username the backend stores** (phase 7), so it must be deterministic.
   - `pre_social_login`: connect to an existing kpi user with the same email (migrates existing Kobo accounts).
   - On every login: set `is_superuser`/`is_staff` from `SUPER_ADMIN` in the `roles` claim; refuse login (friendly page) if the user has none of `SUPER_ADMIN, ADMIN, MEAL_MANAGER, DATA_MANAGER, PROJECT_DATA_OFFICER, ENUMERATOR`.
3. **Login redirect:** `/accounts/login/` → `/accounts/oidc/keycloak/login/` (`SOCIALACCOUNT_LOGIN_ON_GET = True`), so neither kpi nor Enketo ever shows the password form. Keep `/accounts/login/?local=1` for a break-glass Django superuser.
4. **Pre-provisioning API** (superuser token only): `PUT /api/v2/sso/users/{username}/` creates or updates a user (email, names, active, unusable password). The backend needs it to grant form permissions before the user's first Kobo login; KPI's own user API is read-only.
5. **Branding:** logo/colours in kpi templates (optional, kept to a separate static folder).

### 6.3 Enketo

- Config only (`kobo-env` → enketo `config.json`): `linked form and data server.authentication.url = https://kf.<d>/accounts/login/?next={RETURNURL}`, which now lands in Keycloak. Authentication then rides kpi's `.domain` session cookie.
- Fork only for branding/`frame-ancestors`. The gateway already sets the header, so a fork may not be needed at all; keep the fork for when it is.

### 6.4 ODK / KoboCollect: a real gap to decide on

KoboCollect authenticates to `kc.<d>` with HTTP Basic/Digest against the **kpi password**, and cannot do OIDC. SSO-only users have no kpi password. Options:

| Option | Effort | Notes |
|---|---|---|
| A. Enumerators use **Enketo** (web, offline-capable, installable) | none | Recommended default. Works with SSO end to end |
| B. `kobo_sso` adds a **"Data-collection password"** page for SSO users (sets a kpi password, shown with its purpose) | small | Use for KoboCollect users; password lives only in kpi |
| C. Per-form **anonymous submissions** | none | Only for low-risk public forms; no enumerator attribution |

Recommendation: A + B.

### 6.5 Logout propagation (nice-to-have)

Next.js sign-out ends the Keycloak session but not the kpi Django session. Either set kpi `SESSION_COOKIE_AGE` short (e.g. 8 h) for v1, or add an OIDC back-channel logout endpoint in `kobo_sso` (verify the logout token, delete sessions by `sid`) and register it on the `kobo-kpi` client.

**Done when:** signed in at `app.`, opening `https://kf.<d>` lands in the form builder without a prompt; an `ENUMERATOR` opening an Enketo link submits without a prompt; a `VIEWER` is refused by kpi.

---

## Phase 7: Spring Boot → Kobo permission sync

### 7.1 What already exists

`ProjectKpi.assetUid` links project indicators to Kobo assets, and `kobo_pipeline` reads them with `KOBO_TOKEN`. The sync reuses that link: **the assets of a project = distinct `ProjectKpi.assetUid` of the project** (plus any assets added directly to a project, if you add that later).

### 7.2 Backend module `kobo/` (new package beside `auth/` and `corev2/`)

- `KoboClient` (`RestClient`, base `KOBO_API_URL=http://kobo_nginx` with `Host: kf.<d>`, token of a dedicated kpi superuser `me-sync`, **not** the pipeline's token).
- `kobo_username` on `User` (filled by the provisioning rule from §6.2, mirrored from the claim `preferred_username`).
- **Desired state per asset**, computed from backend data:

  | Backend role (user can see the project per `ScopeResolver`) | KPI permissions |
  |---|---|
  | `ENUMERATOR` | `view_asset`, `add_submissions` |
  | `PROJECT_DATA_OFFICER` | + `view_submissions`, `change_submissions` |
  | `MEAL_MANAGER`, `DATA_MANAGER` | + `change_asset`, `validate_submissions`, `delete_submissions` |
  | `ADMIN` (tenant) | + `manage_asset` |
  | `SUPER_ADMIN` | none needed (kpi superuser via §6.2) |
  | `VIEWER`, `DONOR`, `RESEARCHER`, `PARTNER`, … | none |

  Derive these from the user's effective `forms:*` permissions rather than role names, so per-user overrides work: `forms:submit` → enumerator set, `forms:data` → data set, `forms:design` → designer set.
- **Reconcile per asset:** ensure users exist (`PUT /api/v2/sso/users/{username}/`), then `POST /api/v2/assets/{uid}/permission-assignments/bulk/` with the full desired list (the owner is untouched). This endpoint replaces the asset's assignments, which is why decision 4 makes the backend the source of truth.
- **Triggers via an outbox**, same pattern as `messaging/outbox` (`kobo_sync_outbox(asset_uid, reason, attempts, next_attempt_at)`), written in the same transaction as:
  - user role/override/tenant/assignment changes → enqueue all assets the user could see before or after,
  - `ProjectKpi` asset added/removed/changed,
  - project linked entities or program changes.
  A worker (`@Async` after commit + poll, `FOR UPDATE SKIP LOCKED`, retry/backoff) reconciles; a nightly full reconcile (existing ofelia or `@Scheduled`) heals drift.
- **Form listing for the UI:** `GET /v2/forms?projectId=` → the user's visible project assets with name, deployment status and Enketo URL (`/api/v2/assets/{uid}/` `deployment__links`), cached briefly.
- **Asset ownership:** forms designed by a `MEAL_MANAGER` are owned by them in kpi. The `me-sync` superuser can manage any asset, so linking an asset to a project in the framework admin is all that's needed.

**Done when:** assigning a user to a project as `ENUMERATOR` in the IAM UI makes the project's forms appear in their Kobo/Enketo within a minute; removing the assignment removes access.

---

## Phase 8: Production on Portainer

- **Stacks:** `edge` (gateway, certbot), `me` (medb, keycloak, keycloak-config-cli job, meapi, frontend, kobo_pipeline, ofelia), `kobo` (kobo-docker fork). Shared external networks: `edge` (created once: `docker network create edge`) and `internal`.
- **Images** from GHCR by tag (`TAG` as a stack env var); Portainer webhooks (or GitOps polling of a `deploy/` branch) trigger redeploys from CI.
- **Secrets:** Portainer stack env vars or Docker secrets for `KC_DB_PASSWORD`, client secrets (`me-web`, `meapi-admin`, `kobo-kpi`), Entra/Google secrets (now only in Keycloak), `NEXTAUTH_SECRET`, `me-sync` token. Nothing in `.env` files committed.
- **No host ports** except gateway `80/443`. `medb` currently publishes `5432` publicly; don't carry that to prod.
- **Backups:** `medb` (now including the `keycloak` DB): nightly `pg_dump` per database; kobo postgres + mongo via kobo-docker's backup jobs; media volume. Realm config is in git (keycloak-config-cli), so a Keycloak restore is DB + re-apply.
- **Keycloak hardening:** admin console behind IP allowlist (§1.3); MFA for admins; brute-force protection; admin/login events shipped to your log store; `start --optimized`; health checks (`/health/ready` on management port 9000) in compose.
- **Scaling later:** a second Keycloak replica needs its distributed cache (Infinispan/JDBC-ping) configured; not needed initially.

---

## Phase 9: Verification matrix (run in staging before cutover)

| Scenario | Expect |
|---|---|
| Entra user in `ME.MealManager` → app | Dashboards + framework admin; `forms:*` menu; kf. opens without prompt |
| Entra user removed from group, signs in again | Role gone in token → backend role removed → Kobo permissions revoked on next reconcile |
| Google user without roles | Keycloak login OK → app shows "access requested"; admins get the email |
| Admin approves (roles + tenant) | User signs in normally; Keycloak shows role mapping + `tenant_id` |
| `ENUMERATOR` on project P | Sees only P's forms; Enketo submit OK; dashboards hidden; kpi project list shows only P's forms |
| `VIEWER` | Read-only dashboards; kpi refuses login; `/v2` writes → 403 |
| Partner (local Keycloak account + OTP) | Sees aggregates of linked projects only (existing privacy flags) |
| Deactivate a user in IAM UI | Keycloak sessions killed; next API call 401/403 |
| Sign out in app | Keycloak session ended; next sign-in prompts |
| Enketo iframe in app | Loads; same form directly from another origin is refused (frame-ancestors) |
| Token tampering / wrong audience / other realm | 401 |
| Keycloak down | App sign-in fails clearly; already-issued tokens work until expiry (JWKS cached) |

---

## Suggested order and parallel tracks

1. Phase 0 + Phase 1 (gateway, compose split, dev TLS): unblocks everything.
2. Phase 2 (Keycloak realm, roles, theme), in parallel with the Kobo forks' CI setup (Phase 0.2–0.3).
3. Phase 3 + Phase 4 together on one branch (they deploy together), then Phase 5 rehearsal in staging.
4. Cutover.
5. Phase 6 (Kobo SSO), then Phase 7 (permission sync) and the frontend "Data collection" pages (4.5).
6. Phase 8 hardening runs alongside 3–7.

## Open questions

1. Final domain names (`kf.` vs `forms.`), and whether `/meapi` stays publicly routed.
2. KoboCollect: is option A + B (§6.4) acceptable?
3. Is it acceptable that manual sharing in Kobo on project-linked assets is overwritten by the sync (decision 4)?
4. `VIEWER`: published outcomes only, or everything in the tenant?
5. Rename `MEL_STAFF` → `MEAL_MANAGER`, or keep both names?
6. Which Entra tenant(s) federate? Are partner organisations expected to bring their own IdPs (→ Keycloak Organizations sooner)?
7. Is Google federation for a Workspace domain (`hd=`) or any Google account?
