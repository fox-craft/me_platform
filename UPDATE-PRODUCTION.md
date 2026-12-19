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

### Mapping rules release (pipeline, API and dashboards)

* **Order:** the new pipeline needs columns and tables the new API creates (`project_kpi.mapping`,
  `project_form.routing`, `kpi_outcome.numerator/denominator/pending_value`, `outcome_lineage`). Update the whole
  stack together (section 2 does) and check the API started before the next pipeline run.
* Add `PIPELINE_IDENTITY_SECRET` to `kobo_pipeline/.env` (`openssl rand -hex 32`), then
  `docker compose up -d kobo_pipeline`. Keep it: changing it breaks the link between old and new identity hashes.
* **Dashboard figures can change:** "latest value" KPIs now add the latest period's rows across projects and places
  (KPIs whose unit contains `%` are still averaged); before, all were averaged. Note PR13 and PR14 before and after.
  Percentages and ratios are weighted only for outcomes from mapped indicators.
* Existing indicators keep their single-block settings and extract as before. Switch one to mapping rules in its
  dialog, and compare `python -m kobo_pipeline preview` with its current figures before verifying new ones.
* Pipeline behaviour: rejected outcomes no longer return while unchanged, and a failed dump no longer stops the
  other projects' extraction.

### Superseded data logs are now deleted

The pipeline gains a last step, `prune`, that permanently removes dumps a newer one has replaced (see
`kobo_pipeline/README.md`). The **first run after the update removes the copies already accumulated**, so before it:

```sh
docker exec medb sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -t data_log' | gzip > data_log-$(date +%F).sql.gz
docker compose build kobo_pipeline && docker compose up -d kobo_pipeline
docker exec kobo_pipeline_base python -m kobo_pipeline prune --dry-run   # what would be deleted
```

### Documentation site (`documentation/`, `docs/SSV-v1.4-Documentation/`)

Rebuilt and redeployed with the platform: `docker compose up -d --build docs`. **The first time**, the new hostname
it is served at `app.<domain>/guides/`, a path of the app's own hostname: no new DNS record, certificate or host-nginx
block is needed (the host nginx already forwards everything for `app.`).

### Seed data

The bootstrap and framework seeds run once per database (`app_seed_marker`), so a changed seed
(KPIs, programs, targets) does not re-run on an existing production database. Make those changes
from the platform's admin pages.

### SSV library blocks and forms (`kobo_upload_lib/`)

Run from `kobo_upload_lib/` on a machine that can reach the Kobo server, with `KOBO_URL`, `KC_URL` and the three
tokens in `kobo_upload_lib/.env`. Always run the scripts through `./run.sh`, which loads that file. One copy of every
script (`library/`); the versioned material is in `vocabulary/v<MAJOR.MINOR>/` and `forms/<project>/v<MAJOR.MINOR>/`,
and a script is given the version (`1.2.0`).

| Token | Account | Used for |
|---|---|---|
| `KOBO_TOKEN` | `super_admin` | loading and sharing the Library |
| `KOBO_MANAGER_TOKEN` | a Data Manager / MEL staff user | deploying forms (`./run.sh --as manager`) |
| `KOBO_SUBMIT_TOKEN` | an enumerator (regular, not a superuser) | sending data |

```sh
./run.sh check_server.py                                    # all three tokens, the SSV collection, OpenRosa

L=library/load_library_version.py
V=1.2.0                                                     # the SSV version being released
./run.sh $L load $V --dry-run                               # lists what will be loaded; changes nothing
./run.sh $L load $V                                         # skips blocks already there
./run.sh $L load $V --only PRG --replace                    # one block, e.g. a changed PRG (new projects or KPI links)
./run.sh $L share $V --all                                  # give every account access (Add from Library)
```

- Rerun `share $V --all` after new accounts are created; it skips those that already have access.
- Forms and data are separate steps of one script per project: `library/deploy_cas_pvam.py` and `library/deploy_sev.py`,
  `--only deploy` / `--only media` with `./run.sh --as manager`, `--only submit` with the enumerator's token;
  `--ssv-version` picks the form. See `kobo_upload_lib/README.md` and
  [the runbook](kobo_upload_lib/forms/cassava-trial-CAS/reference/CAS_PVAM_UPLOAD_RUNBOOK.md).
- The PRG block's KPI, program and project options come from `vocabulary/v1.2/prg_options/*.csv`, exported from the
  platform by `library/export_prg_options.py`; then `library/build_prg_block.py` and `load $V --only PRG --replace`.
  Forms already built keep their copy of the old options; only new forms get the new ones.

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
