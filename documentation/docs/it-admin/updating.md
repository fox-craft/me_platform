# Updating and rolling back

## Update the platform **(server)**

```sh
git pull && git submodule update --init me_data
docker compose build && docker compose up -d
```

`up -d` recreates only the services whose image or configuration changed. The API applies **schema changes itself on
start** (the schema only gains columns and tables), so there is no migration step.

## Extra steps by what changed

| Changed | Do |
|---|---|
| Gateway (`nginx/templates/`) | `docker compose exec nginx nginx -t`, then `docker compose up -d --force-recreate nginx` |
| KoboToolbox integration, KPI theme (`kobo/iita_kpi`, `kobo/theme`) | `./kobo/kobo.sh build-theme && ./kobo/kobo.sh up` |
| Keycloak theme | `docker compose restart keycloak` |
| Keycloak realm JSON | **not** applied to an existing realm: change it in the admin console, or run the matching script (`keycloak/configure_logout.py`, `keycloak/sso/configure_sso.py`) |
| New environment variables | compare `.env.example` with the server's `.env` first |
| Seed data | run once per database; changes to a seed do not re-run: make them in the platform |
| SSV library blocks | [Loading the library](../data-collection/loading-the-library.md) |
| Documentation | `docker compose up -d --build docs` |

## Verify

```sh
docker compose ps
docker compose logs -f meapi      # started cleanly, no schema errors
```

Then sign in, and check single sign-out between the app and FormBuilder.

## Update KoboToolbox

Read its release notes; bump `KOBO_VERSION` in `kobo/generate-env.py`, the `me_data` submodule and
`kobo/theme/kpi/Dockerfile` together; then `./kobo/kobo.sh generate && ./kobo/kobo.sh build-theme && ./kobo/kobo.sh pull && ./kobo/kobo.sh up`.

## Roll back

```sh
git checkout <previous tag or commit>
git submodule update --init me_data
docker compose build && docker compose up -d
./kobo/kobo.sh build-theme && ./kobo/kobo.sh up     # only if Kobo files changed
```

The schema only grows on update, so older code runs against it. A destructive change would be called out in the release
notes: restore the SQL backup then ([Backups](backups.md)). For nginx, restore the previous config from version control
and `nginx -t && systemctl reload nginx`.
