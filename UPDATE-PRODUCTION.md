# Updating the production server

Steps for deploying a new version of the platform to a server set up as in [DEPLOYMENT.md](DEPLOYMENT.md).
Run everything from the repo directory on the server. If the server uses `docker-compose.prod.yml`
through `COMPOSE_FILE` in `.env`, the commands below need no extra flags.

## 1. Before you start

- Compare `.env.example` with the server's `.env` and add any new variables.
- Note what changed (`git log --oneline <deployed>..origin/main`, `git diff --stat`) so you know which
  of the optional steps in section 3 apply.
- Note the currently deployed commit or tag, for rollback: `git rev-parse --short HEAD`.

## 2. Update the platform

```sh
git pull && git submodule update --init me_data
docker compose build && docker compose up -d
```

`up -d` recreates only the services whose image or config changed. The API applies schema changes
itself on start (Hibernate `update`), so there is no migration step.

## 3. Steps that depend on what changed

### Gateway (`nginx/templates/`), e.g. the Kobo break-glass login fix

Check the rendered config, then recreate the gateway:

```sh
docker compose exec nginx nginx -t        # the service/container may be named differently: docker compose ps
docker compose up -d --force-recreate nginx
```

### KoboToolbox KPI (`kobo/iita_kpi/`, `kobo/theme/`), e.g. the single sign-out fix

The logout menu patch lives in the themed image, so rebuild it and bring KPI up:

```sh
./kobo/kobo.sh build-theme && ./kobo/kobo.sh up
```

Users may need a hard refresh to get the new JavaScript.

### Keycloak

- Theme changes (`keycloak/themes/`): `docker compose restart keycloak`.
- Realm JSON changes (`keycloak/realm/iita-realm.json`) are **not** applied to an existing realm. Change
  the realm in the admin console, or run the matching script, e.g. logout settings:
  `python3 keycloak/configure_logout.py`.
- If Keycloak fails with `Failed to find LOGIN theme enterprise-theme` after a pull, recreate it:
  `docker compose up -d --force-recreate keycloak`.

### Seed data

The bootstrap and framework seeds run once per database (`app_seed_marker`), so a changed seed
(KPIs, programs, targets) does not re-run on an existing production database. Make those changes
from the platform's admin pages.

### SSV library blocks (`kobo_ingest/`), e.g. the new PRG block

Load it into Kobo's library from the machine that has `kobo_ingest` and a Kobo API key:

```sh
cd kobo_ingest/1-vocabulary-v1.3/library
python load_library_version.py load 1.3 --only PRG
```

Run it with `--dry-run` first if the loader supports it for your version.

### Changed secrets

Change them in `.env`, then `docker compose up -d`. `KOBO_SERVICE_TOKEN` and `KC_KOBO_CLIENT_SECRET`
also need `./kobo/kobo.sh up`.

## 4. Verify

```sh
docker compose ps                  # all services up/healthy
docker compose logs -f meapi       # API started cleanly, no schema errors
```

Then in a browser:

1. Sign in to the app through Keycloak.
2. Log out from the app: Kobo and Keycloak sessions end too.
3. Sign in to Kobo (FormBuilder), log out there: the app session ends too.
4. Open `https://formbuilder.<domain>/accounts/login/?local=1` and sign in with the break-glass
   `super_admin`: it stays on Kobo.

## 5. Roll back

```sh
git checkout <previous tag or commit>
git submodule update --init me_data
docker compose build && docker compose up -d
./kobo/kobo.sh build-theme && ./kobo/kobo.sh up     # only if the Kobo files changed
```

The schema only gains columns and tables on update, so older code runs against it. A destructive
manual change would be the exception (see [DEPLOYMENT.md](DEPLOYMENT.md)).

## Quick reference

| Task | Command |
|---|---|
| Update | `git pull && git submodule update --init me_data && docker compose build && docker compose up -d` |
| Restart one service | `docker compose restart meapi` |
| Recreate gateway | `docker compose up -d --force-recreate nginx` |
| Rebuild/restart Kobo | `./kobo/kobo.sh build-theme && ./kobo/kobo.sh up` |
| Restart Kobo service | `./kobo/kobo.sh restart kpi` |
| Logs | `docker compose logs -f <service>` |
