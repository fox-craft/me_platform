# KoboToolbox operations

KoboToolbox (2.026.37) runs next to the platform from the `me_data` submodule, behind the platform's gateway, with
sign-in through Keycloak.

| URL | What |
|---|---|
| `formbuilder.<domain>` | KPI: form building, data, sharing (the **FormBuilder** app) |
| `kc.<domain>` | OpenRosa: KoboCollect and Enketo submit here |
| `ee.<domain>` | Enketo web forms |

## Run it

```sh
git submodule update --init me_data
docker compose up -d            # the platform first (gateway, Keycloak)
./kobo/kobo.sh up               # generates kobo-env/ on first run, then starts
```

Other commands: `./kobo/kobo.sh down | ps | logs [service] | restart [service] | pull | generate | build-theme`, and
`./kobo/kobo.sh fe|be <compose args>` for anything else on the front end (`kobofe`) or back end (`kobobe`).

## How it is wired

- **Two Compose projects**, as kobo-install names them: `kobobe` (Postgres, Mongo, Redis: Kobo's own databases) and
  `kobofe` (KPI, its Celery workers, Enketo, Kobo's nginx, reachable as `kobo-nginx`). The front end joins the
  platform network; no ports are published.
- **Configuration** is rendered by `kobo/generate-env.py` into `kobo-env/` (gitignored; keys in
  `kobo-env/.iita-run.json`). Re-running keeps them.
- **Sign-in:** the gateway sends KPI's login to Keycloak (client `kobo-kpi`). The first sign-in creates the KPI user.
  **The platform decides who gets in and what they see:** permission `formbuilder:access` creates or deactivates the
  account; `formbuilder:all-forms` makes someone a KPI superuser; otherwise they get exactly the forms linked to the
  projects in their data scope. Access is pushed on change and re-synced every 2 and 10 minutes.
- **Shared library:** every active user gets view access to library items owned by the accounts in `KOBO_LIBRARY_OWNERS`
  (default `super_admin`).
- **Data collectors:** each person assigned to collect gets a KPI data collector with a token; links are created by the
  platform's provisioning worker, and removed on unassignment or deactivation.
- **Private API** at `/iita-api/` on KPI, protected by `KOBO_SERVICE_TOKEN` (the same value in the platform API).
- **Theme:** KPI runs the derived image `iita-me/kpi:2.026.37-iita`; Enketo's look comes from the gateway's `ee.` block
  and Enketo settings.

## Break-glass login

If sign-in through Keycloak is down: `https://formbuilder.<domain>/accounts/login/?local=1`, user `super_admin`,
password `super_user_password` in `kobo-env/.iita-run.json`.

## Pipeline access

The pipeline reads Kobo with a **dedicated service user's API key** (`KOBO_TOKEN` in `kobo_pipeline/.env`). Create it in
KPI (Account settings → Security) after Kobo is up.

## Important to know

- Kobo **refuses submissions from a superuser**. People with `formbuilder:all-forms` are superusers, so data is sent by
  enumerators (regular accounts).
- If superusers see form-list errors, orphaned form records (left by deleted projects) can break their list; enumerators
  are not affected.
- Kobo needs at least **8 GB RAM**. The **background worker (Celery)** must run: library uploads wait on it.
- Upgrades: see [Updating](updating.md#update-kobotoolbox).

## Loading the SSV library

[Loading the SSV library and forms](../data-collection/loading-the-library.md).
