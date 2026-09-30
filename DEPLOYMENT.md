# Container deployment

Run these commands from the repository root. Create local configuration files:

```sh
cp backend/.env.example .env.local
cp frontend/.env.local.example frontend/.env.local
cp kobo_pipeline/.env.example kobo_pipeline/.env
```

Configure `.env.local` for the container network:

- Add `POSTGRES_USER`, `POSTGRES_PASSWORD`, and `POSTGRES_DB` for the database container.
- Set `SPRING_DATASOURCE_URL=jdbc:postgresql://medb:5432/<POSTGRES_DB>` and matching datasource credentials.
- Set the SMTP, initial administrator, and JWT configuration to the deployment's values. JWT signing secrets must be valid base64-encoded keys of sufficient length for the signing algorithm.
- Set `APP_SEED_COREV2=false` for production and configure the frontend URL used by email links.

In `frontend/.env.local`, set the session secret, external `NEXTAUTH_URL` or `AUTH_URL`, and any enabled SSO providers. Compose sets `BACKEND_API_URL` to the API's container address. Set `USE_MOCKS=false` and `NEXT_PUBLIC_ENABLE_MOCK_AUTH=false`.

In `kobo_pipeline/.env`, set `PG_DSN` with host `medb` and the same database credentials, plus the Kobo server and token. The pipeline image excludes local credentials from its build context.

Validate and start the stack:

```sh
docker compose config --quiet
docker compose up -d --build
```

The API creates the `me` schema during startup. Wait for the API to be ready before manually running ingestion:

```sh
docker compose exec forest-pipeline /app/kobo_pipeline/run_pipeline.sh
```

The pipeline container stays running on the shared network. Ofelia executes the runner inside it daily at 02:00 UTC, using its environment and preventing overlapping runs. The runner dumps submissions, extracts outcomes, and updates geometry through the package entry points.

Inspect scheduled execution with `docker compose logs ofelia`. No production services need to be started to run configuration validation.
