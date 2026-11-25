# Running the platform locally

Runs the whole stack on your machine and serves it on subdomains of `me.test`
(`app.me.test`, `auth.me.test`, …) through the platform's nginx gateway. For a server, see
[DEPLOYMENT.md](DEPLOYMENT.md).

| URL | What |
|---|---|
| http://app.me.test | The M&E app (signs in through Keycloak) |
| http://auth.me.test | Keycloak (admin console at `/admin`) |
| http://formbuilder.me.test | KoboToolbox KPI, the FormBuilder (optional) |
| http://kc.me.test | KPI's OpenRosa endpoint (optional) |
| http://ee.me.test | Enketo web forms (optional) |
| http://app.me.test/guides/ | The documentation site (user guides, administration, IT, SSV documents) |

## 1. Hostnames (once)

```sh
sudo sh -c 'echo "127.0.0.1 app.me.test auth.me.test formbuilder.me.test kc.me.test ee.me.test" >> /etc/hosts'
```

`formbuilder`, `kc` and `ee` are only needed if you run KoboToolbox.

## 2. Root `.env`

```sh
cp .env.example .env
```

Fill in the blanks (generate each secret with `openssl rand -hex 32`):

- `KC_BOOTSTRAP_ADMIN_PASSWORD`, `KC_DB_PASSWORD`
- `KC_ME_WEB_CLIENT_SECRET` (the app's OIDC client)
- `KC_MEAPI_ADMIN_CLIENT_SECRET` (the API's service account for user provisioning)
- `KC_KOBO_CLIENT_SECRET`, `KOBO_SERVICE_TOKEN` (only for Kobo)

Keep `BASE_DOMAIN=me.test`, `PUBLIC_SCHEME=http`, `KC_START_COMMAND=start-dev` and
`KOBO_URL=http://formbuilder.me.test`.

## 3. Backend `backend/.env.local`

```sh
cp backend/.env.example backend/.env.local
```

Set:

- `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`: the super admin, created in Keycloak on first start.
- `APP_SEED_COREV2`: see [Seed data](#seed-data).
- SMTP settings: the Keycloak realm import and Kobo read them, and invitation emails need them.
  Locally, point them at a catch-all such as MailHog.

`frontend/.env.local` is only needed if you run the frontend with `npm run dev` (below).

## 4. Start the platform

```sh
docker compose up -d --build
docker compose logs -f        # wait until keycloak and the api are healthy
```

Open http://app.me.test and sign in with `APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`. The
Keycloak admin console (http://auth.me.test/admin) takes the `KC_BOOTSTRAP_ADMIN_*` login.

The gateway routes by subdomain and has network aliases for those hostnames, so the containers
reach Keycloak at the same issuer URL as your browser.

## 5. KoboToolbox (optional)

After the platform is up (needs at least 8 GB of RAM; on Apple silicon Enketo runs emulated):

```sh
git submodule update --init me_data
./kobo/kobo.sh up        # first run generates kobo-env/ and builds the themed KPI image
```

More in [kobo/README.md](kobo/README.md): `./kobo/kobo.sh down|ps|logs [svc]|restart [svc]`.

## Seed data

On a fresh database the one-off bootstrap always creates the root IITA tenant, the built-in
roles with their permissions, and the super admin. Whether the framework (units, KPIs, targets,
programs; no projects) is also created depends on `APP_SEED_COREV2` in
`backend/.env.local`:

| Goal | Setting |
|---|---|
| Only roles, permissions, root tenant and super admin | `APP_SEED_COREV2=false` |
| Also IITA's framework: the 7 KPI source units (under IITA), the 20 institutional KPIs (PR1–PR20) with their annual targets, and the 13 programs | `APP_SEED_COREV2=true` |

Both seeds run **once per database** (recorded in `app_seed_marker`), so changing the flag on an
existing database does nothing. To start clean, remove the data first:

- Backend-only (Postgres on :5432): `cd backend && docker compose down`, then move or delete
  `backend/volumes/pg_data`.
- Full stack: drop `medb`'s data and the `keycloak` database. The `iita` realm is imported only
  when it doesn't exist, so recreating the database recreates the realm.
- `APP_BOOTSTRAP_FORCE=true` repeats the bootstrap (tenant, roles, super admin) for one start.

Performance data comes from the Kobo pipeline. Its `demo` command needs projects that report KPIs,
which the seed doesn't create, so create projects first (Admin → Framework → Projects):

```sh
cd kobo_pipeline && python3 -m venv .venv && .venv/bin/pip install -e '.[dev]'
cp .env.example .env     # PG_DSN, KOBO_TOKEN, KOBO_SERVER
.venv/bin/python -m kobo_pipeline demo
```

Users other than the super admin are not seeded: invite them under Identity & Access.

## Running the pieces outside Docker

- **Frontend with hot reload**: `cd frontend && npm install && cp .env.local.example .env.local`
  (`npx auth secret` for `AUTH_SECRET`), then `npm run dev` → http://localhost:3000. The `me-web`
  Keycloak client already allows the `localhost:3000` redirect URIs. Keycloak and the API must
  be running.
- **Backend**: `cd backend && ./mvnw spring-boot:run` → http://localhost:5000/meapi (starts the
  compose database automatically).

## Day to day

- Stop: `docker compose down` (data stays in the volumes).
- Rebuild one service: `docker compose up -d --build <service>`.
- Change the Keycloak realm in the admin console; the realm file is not re-imported.
- A second, isolated instance needs its own Compose project name (`-p`), ports and data
  directories, or it collides with the first on :5432, :5000 and the volumes.
