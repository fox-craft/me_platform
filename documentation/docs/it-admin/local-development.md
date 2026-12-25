# Local development

Runs the whole stack on one machine, on subdomains of `me.test`, through the platform's gateway.

## Once

```sh
sudo sh -c 'echo "127.0.0.1 app.me.test auth.me.test formbuilder.me.test kc.me.test ee.me.test" >> /etc/hosts'
cp .env.example .env              # fill in the secrets (openssl rand -hex 32)
cp backend/.env.example backend/.env
```

Keep `BASE_DOMAIN=me.test`, `PUBLIC_SCHEME=http`, `KC_START_COMMAND=start-dev`. Set the super admin
(`APP_DEFAULT_USERNAME` / `APP_DEFAULT_PASSWORD`), SMTP (a catch-all such as MailHog works) and `APP_SEED_COREV2`
(`true` loads Amilen's framework: units, 20 KPIs with targets, 13 programs).

## Start

```sh
docker compose up -d --build
docker compose logs -f             # until Keycloak and the API are healthy
./kobo/kobo.sh up                  # optional: KoboToolbox (needs 8 GB RAM)
```

| URL | What |
|---|---|
| `http://app.me.test` | the app |
| `http://auth.me.test` | Keycloak (admin at `/admin`) |
| `http://formbuilder.me.test`, `kc.`, `ee.` | KoboToolbox |
| `http://app.me.test/guides/` | this documentation |

Sign in with the super admin from `backend/.env`.

## Without Docker

- **Frontend:** `cd frontend && npm install && cp .env.local.example .env.local && npm run dev` → `localhost:3000`
  (Keycloak and the API must run).
- **Backend:** `cd backend && ./mvnw spring-boot:run` → `localhost:5000/meapi`.
- **Documentation:** see [Documentation site](documentation-site.md).

## Day to day

Stop: `docker compose down` (data stays in `volumes/`). Rebuild one service: `docker compose up -d --build <service>`.
The Keycloak realm file is imported only once; change a running realm in its admin console.

## Seed data

The framework seeds run **once per database**; to start clean, delete the database volume (and Keycloak's database).
`APP_BOOTSTRAP_FORCE=true` repeats the bootstrap (root tenant, roles, super admin) for one start.
