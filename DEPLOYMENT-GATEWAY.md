# Gateway deployment: amilenafrica.com

How the IITA Data Collection and M&E Platform is deployed on one Linux server with its **own gateway
container** behind the server's nginx. It is a shorter, role-split version of `DEPLOYMENT.md` (kept as the
full runbook, with Keycloak hardening, backups and troubleshooting detail) for this one domain. The files
it refers to are in `deploy/amilenafrica.com/`.

Two people are involved:

| Role | Does | Sections |
|---|---|---|
| **IT** (server nginx, DNS, certificate, firewall) | 1 to 4 | §3 |
| **Platform admin** (Docker, configuration, seeding) | 5 to 11 | §4 to §8 |

## 1. The setup

```
browser ──443──▶ server nginx (TLS; one config file, 5 hostnames)
                    │  proxy_pass http://127.0.0.1:8081   (Host header kept)
                    ▼
                me-proxy: the platform's gateway container (routes by Host)
      ┌─────────────┼───────────────┬──────────────────────────────┐
 app.  ▼        auth. ▼        formbuilder. / kc. / ee. ▼
 frontend:3000  keycloak:8080   kobo-nginx (KoboToolbox: KPI, OpenRosa, Enketo)
 /meapi/ → meapi:5000
      medb (PostGIS 18: app data + Keycloak's database)     kobo_pipeline + ofelia (nightly dump/extract)
```

| Hostname | Serves |
|---|---|
| `app.amilenafrica.com` | the M&E app (`/`) and its API (`/meapi/`) |
| `auth.amilenafrica.com` | Keycloak: sign-in for the app and Kobo, account console, admin console (`/admin`) |
| `formbuilder.amilenafrica.com` | KoboToolbox KPI: form builder, data, sharing (FormBuilder roles only) |
| `kc.amilenafrica.com` | KPI's OpenRosa endpoint (KoboCollect and Enketo submit here) |
| `ee.amilenafrica.com` | Enketo web forms, in the platform's look |

All five names must exist, use https, and be the same names everywhere: sign-in redirects, OIDC issuer
URLs and cookies are bound to them. The gateway keeps the Kobo/Enketo routing and theming, so the
server's nginx only needs one block for all five names. Nothing but the gateway is reachable, and only on
`127.0.0.1:8081`.

## 2. Prerequisites

| | |
|---|---|
| Server | Linux x86-64, **16 GB RAM** (KoboToolbox alone wants 8 GB), 4+ vCPU, 100 GB+ disk |
| Software | Docker Engine 24+ with Compose v2.24+, git, python3, curl, openssl, certbot, nginx |
| DNS | A/AAAA record for each of the five names → the server |
| Firewall | 80 and 443 open to the world; 5432, 5000, 3000 and 8081 closed; 443 allowed from Docker's bridge ranges |
| Email | an SMTP account (invitations, password resets, access requests) |
| Optional | a GeoNames username (sub-national area pickers) |

## 3. IT: the server's nginx

Everything IT needs is in `deploy/amilenafrica.com/` (`README.md` there is the one-page version).

1. **DNS**: the five records above.
2. **Certificate**: one certificate covering the five names (or `*.amilenafrica.com`):
   ```sh
   sudo certbot certonly --webroot -w /var/www/certbot --cert-name amilenafrica.com \
     -d app.amilenafrica.com -d auth.amilenafrica.com -d formbuilder.amilenafrica.com \
     -d kc.amilenafrica.com -d ee.amilenafrica.com
   ```
   Any method works if the files end up in `/etc/letsencrypt/live/amilenafrica.com/` (the paths in the config).
3. **nginx**: copy `host-nginx.conf` to `/etc/nginx/conf.d/amilenafrica.conf`, then
   `sudo nginx -t && sudo systemctl reload nginx`. It redirects http to https and forwards all five names
   to `127.0.0.1:8081` with the `Host` header kept. Do not change `proxy_set_header Host $host`: the gateway
   and KoboToolbox route by it. If 8081 is taken, agree another port with the platform admin: it is
   `GATEWAY_PORT` in `.env` and the `proxy_pass` line.
4. **Containers must reach the public names over https** (Keycloak sign-in, Enketo): the platform maps the
   five names to the Docker host, so nginx must listen on 443 on all interfaces (`listen 443 ssl;`, not
   `127.0.0.1:443`), the certificate must be valid for the names, and the Docker bridges must be allowed
   through the firewall:
   ```sh
   sudo ufw allow from 172.16.0.0/12 to any port 443 proto tcp     # or the same rule in firewalld/iptables
   ```
   If this server's nginx itself runs in Docker, see `DEPLOYMENT.md` §6.4.
5. **Check** (once the platform is up):
   ```sh
   curl -sI  https://auth.amilenafrica.com/realms/iita/.well-known/openid-configuration | head -1   # 200
   curl -sI  https://app.amilenafrica.com/ | head -3                                                # 307 → /login
   curl -sI  http://app.amilenafrica.com | head -1                                                  # 301 → https
   ```

## 4. Platform admin: code and configuration

**(server)**
```sh
sudo mkdir -p /opt/iita-me-platform && sudo chown "$USER" /opt/iita-me-platform
git clone <repo-url> /opt/iita-me-platform && cd /opt/iita-me-platform
git submodule update --init me_data            # kobo-docker, pinned to KoboToolbox 2.026.37
```

Generate each secret once with `openssl rand -hex 32` and keep them in a password manager:
`KC_DB_PASSWORD`, `KC_BOOTSTRAP_ADMIN_PASSWORD`, `KC_ME_WEB_CLIENT_SECRET`, `KC_MEAPI_ADMIN_CLIENT_SECRET`,
`KC_KOBO_CLIENT_SECRET`, `KOBO_SERVICE_TOKEN`, the Postgres password, and the app's `AUTH_SECRET`
(`openssl rand -base64 32`).

Copy the four prepared files, fill the `<…>` values, and lock them down:

```sh
cp deploy/amilenafrica.com/root.env          .env
cp deploy/amilenafrica.com/backend.env       backend/.env
cp deploy/amilenafrica.com/frontend.env      frontend/.env
cp deploy/amilenafrica.com/kobo_pipeline.env kobo_pipeline/.env
chmod 600 .env backend/.env frontend/.env kobo_pipeline/.env
```

| File | The values that matter |
|---|---|
| `.env` | `BASE_DOMAIN=amilenafrica.com`, `PUBLIC_SCHEME=https`, `COMPOSE_PROJECT_NAME=iita-me-platform` (pins the Docker network Kobo joins), `COMPOSE_FILE=docker-compose.yml:docker-compose.prod.yml` (publishes only the gateway, on loopback), `GATEWAY_PORT=8081`, `KC_START_COMMAND=start`, `KC_SSL_REQUIRED=all`, the Keycloak secrets, `KOBO_URL=https://formbuilder.amilenafrica.com`, `KOBO_SERVICE_TOKEN` |
| `backend/.env` | database name/user/password (the same password twice), SMTP, `APP_EMAIL_ORIGIN=no-reply@amilenafrica.com`, `APP_FRONTEND_URL=https://app.amilenafrica.com`, the first super admin `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`, `APP_ACCESS_REQUEST_EMAILS`, `APP_SEED_COREV2=true` |
| `frontend/.env` | `AUTH_SECRET`, optional `GEONAMES_USERNAME` (the app's URL, issuer, client secret and API URL come from `.env` through `docker-compose.yml`) |
| `kobo_pipeline/.env` | `PG_DSN` (with the Postgres password), `KOBO_SERVER=https://formbuilder.amilenafrica.com`, `KOBO_TOKEN` (later, §6) |

## 5. Start the platform

```sh
docker compose config --quiet                 # validates .env and the overlay; fix what it reports
docker compose build                          # first time: several minutes
docker compose up -d
docker compose ps
docker compose logs -f keycloak meapi         # until both report started; Ctrl-C
```
Order is handled by Compose: `medb` → Keycloak's database → `keycloak` (imports the `iita` realm on first start
only) → `meapi` (creates the schema, seeds, creates the super admin and their Keycloak account) → `frontend`.

Then open `https://app.amilenafrica.com` and sign in with `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`.

## 6. Seed data and KoboToolbox

### 6.1 What is seeded
With `APP_SEED_COREV2=true` the first start loads the KPI framework into the empty database: 24 KPIs, 8
programs and their KPIs, 10 projects with their project KPIs (the Kobo block and questions each is read
from) and 50 activities. Always, with or without the flag, the API also creates the root tenant (IITA), the
12 built-in roles with their permissions, and the super admin. Nothing else is seeded: **create the IITA
service units, partners, donors and users from the platform** (Admin → Identity & Access) and link them to
their entities. The flag does nothing on a database that already has KPIs, so leaving it on is harmless.

### 6.2 Demo performance data (optional)
```sh
docker exec kobo_pipeline_base python -m kobo_pipeline demo
```
About 27,000 synthetic submissions (one data log per project; each submission answers the question `kpi`
with the code of the one KPI it reports on), targets and baselines, then the submission rows for the map and
the outcomes (years before the current one marked VERIFIED). About 10 seconds; re-running replaces only the
synthetic data. Skip it for a production database that will be fed from Kobo. The seeded project KPIs are
marked synthetic, so the nightly `dump` skips them; to move a project to real Kobo data, edit its project
KPIs (asset uid, block and question keys, type `kobo`).

### 6.3 KoboToolbox
Start it **after** the platform. It runs as two extra Compose projects on the platform's network.
```sh
./kobo/kobo.sh generate        # renders kobo-env/ for https://formbuilder.amilenafrica.com (secrets in kobo-env/.iita-run.json)
chmod -R go-rwx kobo-env
./kobo/kobo.sh build-theme     # IITA-themed KPI image (webpack; 10 to 20 min the first time)
./kobo/kobo.sh up
./kobo/kobo.sh ps && ./kobo/kobo.sh logs kpi     # the first start runs KPI's migrations; wait for it to settle
```
Check: `https://formbuilder.amilenafrica.com` sends you to Keycloak and signs you in (only the roles in
the `formbuilder:access` permission get in: by default SUPER_ADMIN, ADMIN, MEL_STAFF, DATA_MANAGER; set per user in the platform). Break-glass if SSO is down:
`/accounts/login/?local=1`, user `super_admin`, password under `super_user_password` in
`kobo-env/.iita-run.json`. Then in KPI: Account settings → Security → copy the API key into
`kobo_pipeline/.env` as `KOBO_TOKEN` (a dedicated service user), and `docker compose up -d kobo_pipeline`.

## 7. First-day hardening in Keycloak

Admin console: `https://auth.amilenafrica.com/admin` (master realm, `KC_BOOTSTRAP_ADMIN_*`).

1. Create a named admin user in the master realm (role `admin`, 2FA), sign in as them, delete the bootstrap admin.
2. Realm `iita` → Clients → `me-web`: remove the `http://localhost:3000/...` redirect URIs and the `localhost`
   post-logout URI that the import ships for development.
3. Realm settings: display name and email "From display name" read "IITA Data Collection and M&E Platform";
   *Require SSL* is `all`; Email → *Test connection*.
4. Change the platform super admin's password (Account console → Signing in).
5. Optional: restrict `/admin` and `/realms/master` on `auth.` to the office network (`DEPLOYMENT.md` §9, item 6).
   Optional institutional SSO: `keycloak/sso/README.md`.

## 8. Acceptance checklist

| Check | Expect |
|---|---|
| `https://app.amilenafrica.com` | Keycloak sign-in (IITA theme), then the app |
| Dashboards, Data, GIS Map | load without 401/403 as the super admin |
| App launcher | all apps shown; FormBuilder opens `formbuilder.` already signed in, and is disabled for roles outside its four |
| Link a form, assign a data collector | the collector gets Enketo/KoboCollect links (`ee.` / `kc.`) |
| Open an Enketo link, submit | the submission appears in KPI (Data) |
| `docker exec kobo_pipeline_base /app/kobo_pipeline/run_pipeline.sh` | dump, extract and geom finish; outcomes appear under Admin → Data → Outcomes |
| Sign out of the app | Keycloak and FormBuilder are signed out too (and the reverse) |
| Invitation email | arrives; its link opens `auth.` over https |
| `curl -sI http://app.amilenafrica.com` | 301 → https |

## 9. Operating it

```sh
docker compose ps && ./kobo/kobo.sh ps
docker compose logs -f --tail=200 meapi frontend keycloak nginx        # nginx = the gateway container
sudo tail -f /var/log/nginx/error.log                                   # the server's nginx
```
- **Update**: `git pull && git submodule update --init me_data && docker compose build && docker compose up -d`.
  Schema changes are applied by the API on start. **After any pull, merge or branch switch that touches
  `keycloak/themes/`, run `docker compose up -d --force-recreate keycloak`**: git replaces the theme directory
  and the running container keeps a stale, empty mount (symptom: Keycloak 500 with
  `Failed to find LOGIN theme enterprise-theme`).
- **Gateway config** (`nginx/templates`): `docker compose up -d --force-recreate nginx`.
- **Changing the domain or a secret**: edit `.env`, then `docker compose up -d` (and `./kobo/kobo.sh up` for
  `KOBO_SERVICE_TOKEN` / `KC_KOBO_CLIENT_SECRET`); client secrets must also be changed in Keycloak.
- **Nightly pipeline**: Ofelia runs `run_pipeline.sh` at 02:00 UTC; or from the host's cron:
  `0 2 * * * docker exec kobo_pipeline_base /app/kobo_pipeline/run_pipeline.sh`.
- **Backups** (platform data and Keycloak share `medb`):
  `docker exec medb pg_dumpall -U <POSTGRES_USER> | gzip > backup-$(date +%F).sql.gz`; also keep `kobo-env/`
  (losing `.iita-run.json` loses Kobo's keys), Kobo's database and media volumes, and the four config files.
  Test a restore once. Details in `DEPLOYMENT.md` §12 and §13.

## 10. If something is wrong

| Symptom | Cause / fix |
|---|---|
| Redirect loop on `app.` / `auth.`, or links and cookies use `http://` | the server's nginx is not sending `X-Forwarded-Proto https` (it is in `host-nginx.conf`). Test: `curl -sI -H 'X-Forwarded-Proto: https' -H 'Host: app.amilenafrica.com' http://127.0.0.1:8081/` |
| Keycloak "HTTPS required" | same cause (`KC_SSL_REQUIRED=all` with a request that arrived without the https header) |
| `502 Bad Gateway` on any name | the gateway is down or on another port: `docker compose ps`, `curl -sI http://127.0.0.1:8081/ -H 'Host: app.amilenafrica.com'` |
| Kobo names give 502 / "host not found in upstream kobo-nginx" | Kobo is not up (`./kobo/kobo.sh up`) or the network name differs (`COMPOSE_PROJECT_NAME`) |
| `OIDC issuer mismatch`, `ECONNREFUSED …:443`, `fetch failed` in `docker logs me-ui` | containers cannot reach the public names: nginx on all interfaces, certificate valid, Docker-bridge firewall rule (§3, item 4); `docker inspect me-ui \| grep -A6 ExtraHosts` |
| API 401 on every call, `Invalid issuer` | `KEYCLOAK_ISSUER_URI` must equal `https://auth.amilenafrica.com/realms/iita`; it comes from `PUBLIC_SCHEME` and `BASE_DOMAIN` in `.env` |
| `502` right after login | response header size: the config already raises the proxy buffers; keep them if you merge it into another file |
| Keycloak 500, `Failed to find LOGIN theme` | stale theme mount, see §9 |
| Kobo sign-in: "No access to data collection" | the user lacks the `formbuilder:access` permission (or the API has not synced them yet: up to 2 minutes) |
| Emails do not arrive | SMTP in `backend/.env`; for invitations and password resets also the realm's Email settings in Keycloak |
