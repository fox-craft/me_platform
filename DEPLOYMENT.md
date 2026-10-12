# Container deployment

Run these commands from the repository root. Create local configuration files:

```sh
cp .env.example .env
cp backend/.env.example backend/.env.local
cp frontend/.env.local.example frontend/.env.local
cp kobo_pipeline/.env.example kobo_pipeline/.env
```

In `.env`, set `BASE_DOMAIN` (apps are served on `app.<BASE_DOMAIN>` and `auth.<BASE_DOMAIN>`), `PUBLIC_SCHEME`, and the Keycloak secrets: the master-realm admin password, Keycloak's database password, and the `me-web` and `meapi-admin` client secrets (`openssl rand -hex 32`). Compose passes them to Keycloak, the API and the frontend. In production use `KC_START_COMMAND=start`, `KC_SSL_REQUIRED=all` and `PUBLIC_SCHEME=https`, terminate TLS at the gateway, and restrict `auth.<BASE_DOMAIN>/admin` to administrators' networks. Locally, map the hostnames in `/etc/hosts`:

```
127.0.0.1 app.me.test auth.me.test formbuilder.me.test kc.me.test ee.me.test
```

Configure `.env.local` for the container network:

- Add `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` for the database container.
- Set `SPRING_DATASOURCE_URL=jdbc:postgresql://medb:5432/<POSTGRES_DB>` and matching datasource credentials.
- Set the SMTP and initial administrator configuration to the deployment's values. Keycloak sends invitations and password resets with the same SMTP settings; the initial administrator is created in Keycloak with `APP_DEFAULT_PASSWORD` on first start.
- Set `APP_SEED_COREV2=false` for production and configure the frontend URL used by email links.

In `frontend/.env.local`, set the session secret (`AUTH_SECRET`). Compose sets `BACKEND_API_URL`, `AUTH_URL` and the Keycloak client settings. Organisation SSO (Microsoft Entra, Google, any OpenID Connect provider) is connected in Keycloak only, with `keycloak/sso/configure_sso.py` and one env file per institution: see `keycloak/sso/README.md`.

In `kobo_pipeline/.env`, set `PG_DSN` with host `medb` and the same database credentials, plus the Kobo server and token. The pipeline image excludes local credentials from its build context.

Validate and start the stack:

```sh
docker compose config --quiet
docker compose up -d --build
```

KoboToolbox runs as two separate Compose projects behind the same gateway; start it after the platform with `./kobo/kobo.sh up` (see `kobo/README.md`), and add `formbuilder.`, `kc.` and `ee.<BASE_DOMAIN>` to DNS. Keycloak imports the `iita` realm (roles, clients, branded theme) on its first start. The API creates its tables during startup. Wait for the API to be ready before manually running ingestion:

```sh
docker compose exec forest-pipeline /app/kobo_pipeline/run_pipeline.sh
```

The pipeline container stays running on the shared network. Ofelia executes the runner inside it daily at 02:00 UTC, using its environment and preventing overlapping runs. The runner dumps submissions, extracts outcomes, and updates geometry through the package entry points.

Inspect scheduled execution with `docker compose logs ofelia`. No production services need to be started to run configuration validation.
