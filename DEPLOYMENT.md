# Production deployment runbook

Deploys the Amilen Data Collection and M&E Platform on a Linux server that already runs an nginx
reverse proxy for other Docker services. The server's nginx ends TLS and forwards the platform's
subdomains to the platform's own gateway container; nothing else about the platform is exposed.

> Commands marked **(server)** run on the Linux server, from the repository root
> (`/opt/iita-me-platform` below). The examples use `amilenafrica.com`; `deploy/amilenafrica.com/` has the same settings as ready-to-copy files, including the host nginx config for IT.

## 1. What gets deployed

```
Internet ──443──▶ server nginx (existing; TLS, one server block per subdomain)
                      │  proxy_pass http://127.0.0.1:8081   (Host header kept)
                      ▼
                  me-proxy  (platform gateway container, routes by Host)
        ┌────────────┼──────────────┬─────────────────────────┐
   app.  ▼       auth. ▼        formbuilder. / kc. / ee. ▼
 frontend:3000   keycloak:8080     kobo-nginx:80  (KoboToolbox: KPI, OpenRosa, Enketo)
 /meapi/ → meapi:5000
        medb (PostGIS 18: app data + Keycloak DB)      kobobe: Kobo's own Postgres, Mongo, Redis
        kobo_pipeline + ofelia (nightly dump/extract)
```

| Subdomain | Serves | Behind the gateway |
|---|---|---|
| `app.amilenafrica.com` | the M&E app (`/`) and its API (`/meapi/`) | `frontend:3000`, `meapi:5000` |
| `auth.amilenafrica.com` | Keycloak: sign-in for the app and Kobo, account console, admin console (`/admin`) | `keycloak:8080` |
| `formbuilder.amilenafrica.com` | KoboToolbox KPI: form builder, data, sharing | `kobo-nginx` |
| `kc.amilenafrica.com` | KPI's OpenRosa endpoint (KoboCollect and Enketo submit here) | `kobo-nginx` |
| `ee.amilenafrica.com` | Enketo web forms (themed by the gateway) | `kobo-nginx` |

All five names must exist, use https and be the **same** names everywhere: sign-in redirects,
OIDC issuer URLs and cookies are bound to them.

Why keep the platform's own gateway behind your nginx instead of routing straight to the
containers: it holds the Kobo/Enketo routing and theming (`sub_filter`, favicons, the
`/accounts/login/` → Keycloak redirect). Your nginx only needs five identical server blocks.

## 2. Prerequisites

| | |
|---|---|
| Server | Linux x86-64 (the Postgres/PostGIS and Enketo images are amd64 only), **16 GB RAM** (KoboToolbox alone wants 8 GB), 4+ vCPU, 100 GB+ disk |
| Software | Docker Engine 24+ with **Compose v2.24+** (the overlays use `!reset` / `!override`), git, python3, curl, openssl, certbot (or your TLS tooling) |
| nginx | the existing one, with `listen 443 ssl` on **all interfaces** (containers reach it through the Docker host address, §6). Docker or host install both work, see §6.4 |
| DNS | an A/AAAA record for each of the five names → the server |
| Firewall | 80/443 open to the world; **5432, 5000, 3000, 8081 closed** (the overlay binds nothing public); allow 443 from Docker's bridge ranges (§6.3) |
| Email | an SMTP account (invitations, password resets, access requests) |
| Optional | a GeoNames account name (sub-national area pickers) |

## 3. Get the code and secrets

**(server)**
```sh
sudo mkdir -p /opt/iita-me-platform && sudo chown "$USER" /opt/iita-me-platform
git clone <repo-url> /opt/iita-me-platform && cd /opt/iita-me-platform
git submodule update --init me_data            # kobo-docker, pinned to KoboToolbox 2.026.37
```

Generate the secrets once and keep them in your password manager (each `openssl rand -hex 32`):
`KC_DB_PASSWORD`, `KC_BOOTSTRAP_ADMIN_PASSWORD` (any strong password), `KC_ME_WEB_CLIENT_SECRET`,
`KC_MEAPI_ADMIN_CLIENT_SECRET`, `KC_KOBO_CLIENT_SECRET`, `KOBO_SERVICE_TOKEN`, the app's
`AUTH_SECRET`, and the Postgres password.

Create the local configuration files (all four are gitignored):
# start here
```sh
cp .env.example .env
cp backend/.env.example backend/.env
cp frontend/.env.local.example frontend/.env
cp kobo_pipeline/.env.example kobo_pipeline/.env
chmod 600 .env backend/.env frontend/.env kobo_pipeline/.env
```

### 3.1 `.env` (repo root)
Set (everything else keeps its default):

```ini
COMPOSE_PROJECT_NAME=iita-me-platform          # pins the Docker network name Kobo joins
COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml
GATEWAY_PORT=8081                              # loopback port of the gateway; any free one

BASE_DOMAIN=amilenafrica.com
PUBLIC_SCHEME=https
KC_START_COMMAND=start                         # production Keycloak (theme caching, no dev mode)
KC_SSL_REQUIRED=all

KC_BOOTSTRAP_ADMIN_USERNAME=admin
KC_BOOTSTRAP_ADMIN_PASSWORD=<secret>
KC_DB_USERNAME=keycloak
KC_DB_PASSWORD=<secret>
KC_ME_WEB_CLIENT_SECRET=<secret>
KC_MEAPI_ADMIN_CLIENT_SECRET=<secret>
KC_KOBO_CLIENT_SECRET=<secret>

KOBO_URL=https://formbuilder.amilenafrica.com
KOBO_SERVICE_TOKEN=<secret>
```

### 3.2 `backend/.env.local` (API, database, SMTP)

```ini
SPRING_PROFILES_ACTIVE=prod
SPRING_SERVER_PORT=5000

POSTGRES_DB=monitoring
POSTGRES_USER=monitoring
POSTGRES_PASSWORD=<secret>
SPRING_DATASOURCE_URL=jdbc:postgresql://medb:5432/monitoring
SPRING_DATASOURCE_USERNAME=${POSTGRES_USER}
SPRING_DATASOURCE_PASSWORD=<same secret as POSTGRES_PASSWORD>
SPRING_JPA_HIBERNATE_DDL_AUTO=update
SPRING_JPA_SHOW_SQL=false

SPRING_SMTP_HOST=<smtp host>
SPRING_SMTP_PORT=587
SPRING_SMTP_USER=<user>
SPRING_SMTP_PASS=<password>
SPRING_SMTP_DEBUG=false
APP_EMAIL_ORIGIN=<from address, e.g. no-reply@amilenafrica.com>

# the first super admin: created in the database and in Keycloak on first start. Change the password afterwards (§9).
APP_DEFAULT_USERNAME=<admin email>
APP_DEFAULT_PASSWORD=<strong password>

APP_FRONTEND_URL=https://app.amilenafrica.com
APP_ACCESS_REQUEST_EMAILS=<comma separated admin emails>
```
`APP_SEED_COREV2` (default `false`) seeds the KPI framework once per database: set it to `true` for the
first start of a new deployment and see §7.1. `APP_BOOTSTRAP_FORCE=true` (one start only) repeats the root tenant /
roles / super admin bootstrap, the way back in if the super admin was deleted.
The issuer/Keycloak URLs come from `.env`; ignore the `KEYCLOAK_*` lines in `.env.example`.

### 3.3 `frontend/.env.local` (app)

```ini
AUTH_SECRET=<openssl rand -base64 32>
GEONAMES_USERNAME=<optional>
```
(Auth URL, issuer, client id/secret, `KOBO_URL` and the API URL are set by `docker-compose.yml`.)

### 3.4 `kobo_pipeline/.env` (nightly pipeline)

```ini
PG_DSN=postgresql://monitoring:<POSTGRES_PASSWORD>@medb:5432/monitoring
KOBO_SERVER=https://formbuilder.amilenafrica.com
KOBO_TOKEN=<set after Kobo is up, §8>
KOBO_PAGE_SIZE=1000
```
### You can start from here
## 4. DNS and certificates

1. Create the five A records (`app`, `auth`, `formbuilder`, `kc`, `ee`) → the server's IP. Check
   with `dig +short app.amilenafrica.com`.
2. Add the plain-HTTP server block from §5 (the `:80` one) so certbot can validate, reload nginx.
3. Issue one certificate covering all five names:
   ```sh
   sudo certbot certonly --nginx --cert-name amilenafrica.com \
     -d app.amilenafrica.com -d auth.amilenafrica.com -d formbuilder.amilenafrica.com -d kc.amilenafrica.com -d ee.amilenafrica.com
   ```
   (or `--webroot -w <your acme webroot>`, or a wildcard through your DNS provider's plugin;
   adapt the two `ssl_certificate` lines in §5.) Renewal is certbot's timer; make sure it reloads
   nginx: `sudo certbot renew --deploy-hook "systemctl reload nginx" --dry-run`.

## 5. The server's nginx

One file, `/etc/nginx/conf.d/iita-me.conf` (use `sites-available/` if that is your layout). All five
subdomains are identical: they send **everything** to the gateway with the `Host` header
preserved, and the gateway decides.

```nginx
# --- http: redirect everything (certbot's validation path stays reachable) ---
server {
    listen 80;
    listen [::]:80;
    server_name app.amilenafrica.com auth.amilenafrica.com formbuilder.amilenafrica.com kc.amilenafrica.com ee.amilenafrica.com;
    location /.well-known/acme-challenge/ { root /var/www/certbot; }   # your ACME webroot, if you use one
    location / { return 301 https://$host$request_uri; }
}

# --- https: the five platform subdomains ---
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    http2 on;
    server_name app.amilenafrica.com auth.amilenafrica.com formbuilder.amilenafrica.com kc.amilenafrica.com ee.amilenafrica.com;

    ssl_certificate     /etc/letsencrypt/live/amilenafrica.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/amilenafrica.com/privkey.pem;
    # your server's usual TLS settings (protocols, ciphers, session cache) go here / are included
    add_header Strict-Transport-Security "max-age=31536000" always;

    # Kobo submissions with photos/audio, XLSForm uploads
    client_max_body_size 100m;
    # OIDC redirects and session cookies make large headers
    large_client_header_buffers 4 32k;
    proxy_buffer_size 128k;
    proxy_buffers 8 256k;
    proxy_busy_buffers_size 256k;
    proxy_read_timeout 300s;
    proxy_send_timeout 300s;

    location / {
        proxy_pass http://127.0.0.1:8081;            # GATEWAY_PORT
        proxy_http_version 1.1;
        proxy_set_header Host $host;                  # the gateway routes by this: do not change it
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto https;     # apps build https URLs and secure cookies from this
        proxy_set_header X-Forwarded-Host $host;
        proxy_set_header X-Forwarded-Port 443;
    }
}
```
Check and apply: `sudo nginx -t && sudo systemctl reload nginx`.

Subdomain mapping at a glance (what the gateway does with the `Host` your nginx passes through):

| Host | Gateway route |
|---|---|
| `app.` | `/` → frontend, `/meapi/` → API |
| `auth.` | Keycloak (plus the themed favicon) |
| `formbuilder.` | KPI (its `/accounts/login/` redirects to Keycloak) |
| `kc.` | KPI OpenRosa (Kobo's nginx) |
| `ee.` | Enketo (themed through `sub_filter`) |
| any other host | 302 to `app.` |

## 6. Containers reaching the public names

The apps talk to Keycloak (and Enketo to KPI) by the **public https** URLs: the OIDC issuer in
tokens must match exactly. Inside Docker those names would resolve to the gateway, which only
speaks http, so the production overlays map them to the Docker host (`extra_hosts:
…:host-gateway`), i.e. to your nginx on 443 with the real certificate. This is already in
`docker-compose.prod.yml` and `kobo/docker-compose.frontend.prod.yml` (applied by `kobo.sh` when
`PUBLIC_SCHEME=https`). It needs:

### 6.1 nginx listening on every interface
`listen 443 ssl;` (not `listen 127.0.0.1:443`), as in §5.

### 6.2 The certificate is valid for the names
Containers verify TLS; the Let's Encrypt chain is trusted by their images.

### 6.3 Firewall allows the Docker bridges to reach 443
With ufw (Docker's address pools are 172.16.0.0/12 by default):
```sh
sudo ufw allow from 172.16.0.0/12 to any port 443 proto tcp
```
With firewalld or raw iptables, allow the same source range to the host's port 443.

### 6.4 If your nginx itself runs in Docker
Attach it to the platform network so it can reach the gateway by name, and use that instead of
loopback:
```sh
docker network connect iita-me-platform_me-network <nginx-container>
```
then `proxy_pass http://me-proxy:80;` in §5 (the gateway needs no published port: remove the
`nginx.ports` override in `docker-compose.prod.yml`). The container-to-public-name path is
unchanged as long as that nginx container publishes 443 on the host.

## 7. Start the platform

**(server)**
```sh
docker compose config --quiet                 # validates .env and the overlay; fix anything it reports
docker compose build                          # frontend, API, pipeline images (first time: several minutes)
docker compose up -d
docker compose ps
docker compose logs -f keycloak meapi         # until both report started; Ctrl-C
```
Startup order is handled by Compose: `medb` → `keycloak-db-init` (creates Keycloak's database) →
`keycloak` (imports the `iita` realm from `keycloak/realm/iita-realm.json` on first start only) →
`meapi` (creates the schema, the super admin and their Keycloak account) → `frontend`.

Smoke test (from anywhere):
```sh
curl -sI  https://auth.amilenafrica.com/realms/iita/.well-known/openid-configuration | head -1   # 200
curl -s   https://auth.amilenafrica.com/realms/iita/.well-known/openid-configuration | grep -o '"issuer":"[^"]*"'
                                                                      # "https://auth.amilenafrica.com/realms/iita"
curl -sI  https://app.amilenafrica.com/ | head -3                          # 307 → /login
```
And that containers can reach the public names (the hairpin of §6):
```sh
docker exec me-ui wget -qO- https://auth.amilenafrica.com/realms/iita/.well-known/openid-configuration | head -c 80
```
Then open `https://app.amilenafrica.com`, sign in with `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`.

### 7.1 Seed the KPI framework and the demo performance data (new databases)

A new deployment starts from clean seed data, in two parts.

**Framework, identity and access: at first start, with `APP_SEED_COREV2=true` in `backend/.env.local`.**
`meapi` creates the schema and then, only while the database has no KPIs, loads `backend/src/main/resources/seed/corev2/*.csv`:
the 24 KPIs, 8 programs and the KPIs each reports, 10 projects (budget, status, countries) with each project's KPIs (the
Kobo block and questions each is read from) and 50 activities, all linked by code. Once per database (`app_seed_marker`
row `COREV2_FRAMEWORK`; a database that already has KPIs is only marked, not touched). With or without the flag, the first start
also creates the root tenant (Amilen), the 12 built-in roles with their permissions and the super admin from
`APP_DEFAULT_USERNAME` (marker `BOOTSTRAP`), and never again: deleting or renaming them later sticks. Every start still
syncs the permission catalog. If the super admin is lost, start once with `APP_BOOTSTRAP_FORCE=true` and unset it.
Nothing else is seeded: no users, no Amilen service units, partners or donors. Sign in as the super admin and create
those, and the users, from the platform. Leaving the flag on is harmless (the marker stops a second seed), but set it
back to `false`.

**Synthetic performance data: once, after the API is up, with the pipeline container.** It is optional (skip it for a
production database that will be fed from Kobo).
```sh
docker exec kobo_pipeline_base python -m kobo_pipeline demo
```
`demo` writes about 27,000 synthetic submissions as one `data_log` per project (each submission answers the question `kpi`
with the code of the one KPI it reports on), their targets and baselines, then explodes the submissions with their location
and KPI (`geom`) and computes the outcomes (`extract`), marking the years before the current one VERIFIED. About 10 seconds.
Re-running it replaces only the synthetic data (`--project CODE` for one project, `--scale 0.3` for a smaller volume).
The seeded ProjectKpis are marked `dataSourceConfig.type = synthetic`, so the nightly `dump` skips them; to move a project
to real Kobo data, edit its ProjectKpis (asset uid, block and question keys, `type` `kobo`) and delete its synthetic data
from the Data admin pages.

## 8. Start KoboToolbox

KoboToolbox runs as two extra Compose projects (`kobobe`: its databases; `kobofe`: KPI, workers,
Enketo, its nginx) on the platform's network. Start it **after** the platform.

**(server)**
```sh
./kobo/kobo.sh generate        # renders kobo-env/ for https://formbuilder.amilenafrica.com (secrets kept in kobo-env/.iita-run.json)
chmod -R go-rwx kobo-env
./kobo/kobo.sh build-theme     # Amilen-themed KPI image iita-me/kpi:2.026.37-iita (webpack; ~10-20 min the first time)
./kobo/kobo.sh up
./kobo/kobo.sh ps
./kobo/kobo.sh logs kpi        # first start runs KPI's migrations; wait for it to settle
```
To build the theme image once and reuse it, push it to your registry and set `KPI_IMAGE=<registry>/kpi:2.026.37-iita` in `.env`
(`kobo.sh up` pulls it when the image is not local).

Check:
1. `https://formbuilder.amilenafrica.com` sends you to Keycloak; sign in with the platform admin: KPI
   creates your user on first sign-in (the user needs the `formbuilder:access` permission, which SUPER_ADMIN has).
2. Break-glass login if SSO is down: `https://formbuilder.amilenafrica.com/accounts/login/?local=1`,
   user `super_admin`, password under `super_user_password` in `kobo-env/.iita-run.json`.
3. In KPI: Account settings → Security → copy the API key into `kobo_pipeline/.env` as `KOBO_TOKEN`
   (use a dedicated service user), then `docker compose up -d kobo_pipeline`.
4. In the app: Admin → M&E Framework → Projects → a project → **Link a form** lists your KPI forms.

## 9. First-day hardening in Keycloak

Admin console: `https://auth.amilenafrica.com/admin` (master realm, `KC_BOOTSTRAP_ADMIN_*`).

1. **Permanent admin**: create a named admin user in the master realm with the `admin` role and
   2FA, sign in as them, then delete the temporary bootstrap admin.
2. **Realm `iita` → Clients → `me-web`**: remove the two `http://localhost:3000/...` redirect URIs
   and the `localhost` post-logout URI the import ships for development.
3. **Realm settings**: check *Display name* and *Email → From display name* read
   "Amilen Data Collection and M&E Platform", and that *Require SSL* is `all`.
4. Change the platform super admin's password (Account console → Signing in), and set the SMTP
   test: Realm settings → Email → *Test connection*.
5. Optional institutional SSO (Microsoft Entra, Google, any OpenID Connect provider; configured in Keycloak only): `python3 keycloak/sso/configure_sso.py apply keycloak/sso/<institution>.env`
   (`keycloak/sso/README.md`). Only if the realm existed before the single sign-out change:
   `python3 keycloak/configure_logout.py` (a fresh import already has it).
6. Restrict the admin console to your office/VPN: in the §5 server block add above `location /`:
   ```nginx
   location ~ ^/(admin|realms/master) { allow <office ip/cidr>; deny all; proxy_pass http://127.0.0.1:8081; proxy_set_header Host $host; proxy_set_header X-Forwarded-Proto https; proxy_set_header X-Forwarded-Host $host; proxy_set_header X-Forwarded-Port 443; }
   ```
   (only for `auth.`: give it its own `server` block, or an `if ($host = auth.amilenafrica.com)` guard).

## 10. Acceptance checklist

| Check | Expect |
|---|---|
| `https://app.amilenafrica.com` | Keycloak sign-in page (Amilen theme), then the app |
| Dashboards, Data, GIS Map | load without 401/403 (admin) |
| App launcher → FormBuilder | opens `formbuilder.` already signed in (no second login) |
| Link a form, assign a data collector | collector gets Enketo/KoboCollect links (`ee.`/`kc.`) |
| Open an Enketo link, submit a form | submission appears in KPI (Data) |
| `docker exec kobo_pipeline_base /app/kobo_pipeline/run_pipeline.sh` | dump + extract finish; outcomes appear under Admin → Data → Outcomes |
| Sign out of the app | Keycloak **and** FormBuilder are signed out too (and the reverse) |
| Invitation email | arrives, link opens `auth.` over https |
| `curl -sI http://app.amilenafrica.com` | 301 → https |

## 11. Operations

### Logs and status
```sh
docker compose ps && ./kobo/kobo.sh ps
docker compose logs -f --tail=200 meapi frontend keycloak nginx
./kobo/kobo.sh logs kpi            # also: enketo_express, nginx
sudo tail -f /var/log/nginx/error.log
```

### Update the platform
```sh
git pull && git submodule update --init me_data
docker compose build && docker compose up -d     # schema changes are applied by the API on start (Hibernate "update")
```
Theme changes in Keycloak (`keycloak/themes`) apply on a Keycloak restart (`start` caches themes).
Realm JSON changes do **not** apply to an existing realm: change it in the admin console, or run
the matching script (`keycloak/configure_logout.py`, `keycloak/sso/configure_sso.py`).

### Update KoboToolbox
Read its release notes, bump `KOBO_VERSION` in `kobo/generate-env.py`, the `me_data` submodule and
`kobo/theme/kpi/Dockerfile` together, then `./kobo/kobo.sh generate && ./kobo/kobo.sh build-theme && ./kobo/kobo.sh pull && ./kobo/kobo.sh up`.

### Restart one service
`docker compose restart meapi` · `./kobo/kobo.sh restart kpi` · `docker compose up -d --force-recreate nginx` (after editing `nginx/templates`).

### Rotate a secret
Change it in `.env` (client secrets: also in Keycloak → Clients → Credentials, or recreate the realm), then
`docker compose up -d`. `KOBO_SERVICE_TOKEN` and `KC_KOBO_CLIENT_SECRET` also need `./kobo/kobo.sh up` (KPI reads them).

### Scheduled pipeline
Inspect scheduled runs with `docker compose logs ofelia`. Ofelia runs `run_pipeline.sh` in `kobo_pipeline_base` at 02:00 UTC (`ofelia.job-exec…schedule` label in
`docker-compose.yml`). Ofelia mounts the Docker socket read-only; if that is unacceptable on your
server, remove the `ofelia` service and run the same command from the host's cron:
`0 2 * * * docker exec kobo_pipeline_base /app/kobo_pipeline/run_pipeline.sh`.

## 12. Backups

What holds state:

| State | Where | Back up with |
|---|---|---|
| Platform data **and** Keycloak (users, realm) | `medb`, volume `./volumes/pg_data` | `docker exec medb pg_dumpall -U monitoring \| gzip > backup-$(date +%F).sql.gz` |
| Kobo forms, submissions | `kobobe` Postgres + Mongo volumes (under `me_data/.vols/`: confirm with `./kobo/kobo.sh be config \| grep -A2 volumes`) and KPI media | stop-free dumps: `./kobo/kobo.sh be exec postgres pg_dumpall -U kobo`, `./kobo/kobo.sh be exec mongo mongodump --archive`; or snapshot the volumes |
| Kobo secrets/config | `kobo-env/` (especially `.iita-run.json`) | copy to a secrets store; **losing it means losing Kobo's keys** |
| Configuration | `.env`, `backend/.env.local`, `frontend/.env.local`, `kobo_pipeline/.env` | copy to a secrets store |
| Certificates | `/etc/letsencrypt` | optional (re-issuable) |

Keep at least 7 daily + 4 weekly copies off the server, and **test a restore** on a scratch host
once (restore the SQL into a fresh `medb`, start the stack, sign in).

## 13. Rollback

- App/API/frontend: `git checkout <previous tag>`, `docker compose build && docker compose up -d`.
  The schema only gains columns/tables on update, so older code runs against it; a destructive
  change would be called out in the release notes: restore the SQL backup then.
- Keycloak: realm edits are in `medb`; restore the dump.
- nginx: `sudo cp` the previous conf from your VCS/backup and `nginx -t && systemctl reload nginx`.

## 14. Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Redirect loop on `app.` / `auth.` after sign-in; or links/cookies use `http://` | The proxy headers are missing: your nginx must send `X-Forwarded-Proto https` (§5). Confirm: `curl -sI -H 'X-Forwarded-Proto: https' http://127.0.0.1:8081/ -H 'Host: app.amilenafrica.com'` |
| Keycloak: "HTTPS required" | `KC_SSL_REQUIRED=all` with a request that arrived without `X-Forwarded-Proto https`; same fix as above |
| Next.js/Auth.js `OIDC issuer mismatch`, `ECONNREFUSED …:443`, `fetch failed` in `docker logs me-ui` | Containers cannot reach the public hostname: re-check §6 (overlay active? `docker inspect me-ui \| grep -A6 ExtraHosts`; firewall rule; nginx on all interfaces) |
| API 401 for every call; `Invalid issuer` | `KEYCLOAK_ISSUER_URI` must equal the realm URL exactly (`https://auth.<BASE_DOMAIN>/realms/iita`); it comes from `PUBLIC_SCHEME` and `BASE_DOMAIN` in `.env` |
| `502` right after login | the response header size: raise `proxy_buffer_size` (§5) |
| `502 Bad Gateway` on a subdomain | gateway or the app is down/starting: `docker compose ps`; nothing listens on `GATEWAY_PORT`: `curl -sI http://127.0.0.1:8081` |
| `host not found in upstream kobo-nginx` or Kobo hosts give 502 | Kobo is not up (`./kobo/kobo.sh up`) or the network name differs: `docker network ls`; keep `COMPOSE_PROJECT_NAME` pinned |
| Kobo pages redirect-loop between http/https, or CSRF "Origin checking failed" | Kobo's own nginx/Django must see `X-Forwarded-Proto https`; check `./kobo/kobo.sh generate` ran **after** `PUBLIC_SCHEME=https` was set, then `./kobo/kobo.sh up` |
| Enketo cannot load a form / "could not fetch" | Enketo reaches `kc.`/`formbuilder.` via the host's nginx: same checks as §6, and `docker exec kobofe-enketo_express-1 getent hosts kc.amilenafrica.com` must show the Docker host address |
| Keycloak container restarting with a hostname error | `BASE_DOMAIN` / `PUBLIC_SCHEME` unset in `.env`; run `docker compose config \| grep KC_HOSTNAME` |
| Emails not arriving | SMTP settings in `backend/.env.local` (API emails) and, for invitations/password resets, the realm's *Email* settings in Keycloak (set from the same file on first import) |
| Kobo sign-in: "No access to data collection" | the user lacks the `formbuilder:access` permission (default roles: SUPER_ADMIN, ADMIN, MEL_STAFF, DATA_MANAGER; per-user override in the platform) or the API has not synced them yet (up to 2 minutes) |
| After changing `docker-compose.prod.yml`/`.env` nothing changes | `docker compose up -d` (it recreates only changed services); `docker compose config` shows the merged result |
| Keycloak sign-in `500`, log `Failed to find LOGIN theme enterprise-theme` / `theme is null` | the container's theme mount is stale: a `git pull`/merge/branch switch replaced the `keycloak/themes/enterprise-theme` directory while Keycloak was running, so the bind mount points at the deleted copy (`docker exec keycloak ls /opt/keycloak/themes/enterprise-theme` is empty). `docker compose up -d --force-recreate keycloak` |

## 15. Security checklist

- [ ] Only 80/443 reach the server; `ss -tlnp` shows 8081 on 127.0.0.1 only and nothing on 5432/5000/3000.
- [ ] `.env`, `backend/.env.local`, `frontend/.env.local`, `kobo_pipeline/.env`, `kobo-env/` are `chmod 600`/`700` and not in git (they are gitignored).
- [ ] Default/bootstrap credentials replaced; temporary Keycloak admin deleted; 2FA on admin users.
- [ ] Keycloak admin console restricted to known networks (§9).
- [ ] `localhost` redirect URIs removed from the `me-web` client.
- [ ] TLS: HSTS on, certificates auto-renewing, `ssl_protocols TLSv1.2 TLSv1.3`.
- [ ] Backups run, are off-server, and a restore was rehearsed.
- [ ] OS and Docker updates scheduled; images re-pulled/rebuilt periodically.

## Appendix A: what the repository provides for this setup

| File | Role |
|---|---|
| `docker-compose.yml` | the platform stack (gateway, Keycloak, API, app, DB, pipeline, scheduler) |
| `docker-compose.prod.yml` | production overlay: gateway published on `127.0.0.1:${GATEWAY_PORT}` only, other ports removed, public hostnames → Docker host (`extra_hosts`), `KEYCLOAK_URL` public |
| `nginx/templates/default.conf.template` | the gateway: routes by subdomain, trusts `X-Forwarded-Proto/Port` from your nginx |
| `kobo/kobo.sh`, `kobo/generate-env.py` | run and configure KoboToolbox for `BASE_DOMAIN` / `PUBLIC_SCHEME` |
| `kobo/docker-compose.frontend.iita.yml`, `…prod.yml` | Kobo on the platform network; production hostname mapping |
| `keycloak/realm/iita-realm.json` | realm imported on first start (clients `me-web`, `meapi-admin`, `kobo-kpi`, roles, mappers, front-channel logout) |
| `keycloak/configure_logout.py`, `keycloak/sso/` | scripts for an existing realm: single sign-out, institutional SSO |
| `kobo/README.md`, `kobo_pipeline/README.md` | details of Kobo integration and the pipeline |

## Appendix B: ports and names

| Name | Container | Port | Published |
|---|---|---|---|
| gateway | `me-proxy` | 80 | `127.0.0.1:8081` (only) |
| app | `me-ui` | 3000 | no |
| API | `meapi` | 5000 (`/meapi`) | no |
| Keycloak | `keycloak` | 8080 | no |
| database | `medb` | 5432 | no |
| Kobo front door | `kobo-nginx` (alias) | 80 | no |
| Docker network | `iita-me-platform_me-network` | | |
