# KoboToolbox in the Amilen M&E platform

KoboToolbox 2.026.37 (KPI for form building, data and sharing; Enketo for web data entry) runs
next to the platform from the `me_data` submodule (fox-craft/kobo-docker), behind the
platform's gateway, with sign-in through the platform's Keycloak.

| URL | What |
|---|---|
| `formbuilder.<BASE_DOMAIN>` | KPI: form building, data, sharing (the "FormBuilder" app in the launcher) |
| `kc.<BASE_DOMAIN>` | KPI's OpenRosa endpoint: KoboCollect and Enketo submit here |
| `ee.<BASE_DOMAIN>` | Enketo web forms |

## Run it

```sh
git submodule update --init me_data            # kobo-docker, pinned to 2.026.37
docker compose up -d                           # the platform first (gateway, Keycloak)
./kobo/kobo.sh up                              # generates kobo-env/ on first run, then starts
```

Locally, add the hostnames to `/etc/hosts`:

```
127.0.0.1 app.me.test auth.me.test formbuilder.me.test kc.me.test ee.me.test
```

Other commands: `./kobo/kobo.sh down | ps | logs [service] | restart [service] | pull | generate`,
and `./kobo/kobo.sh fe|be <docker compose args>` for anything else on the front-end (`kobofe`)
or back-end (`kobobe`) project. Kobo needs at least 8 GB of RAM for itself. On Apple silicon,
Enketo runs emulated (its image is amd64 only).

## How it fits together

- **Configuration** — `kobo/generate-env.py` renders kobo-install's own templates (same
  version) without its interactive setup: domain and scheme from the root `.env`, SMTP from
  `backend/.env.local`, behind a reverse proxy, no Let's Encrypt. It writes `kobo-env/`
  (gitignored: it holds Kobo's database passwords and keys, kept in `kobo-env/.iita-run.json`
  so re-running keeps them) and kobo-docker's `*.override.yml` (ignored by the submodule).
- **Containers** — two Compose projects named as kobo-install names them: `kobobe` (Postgres,
  Mongo, Redis; Kobo's own databases, not `medb`) and `kobofe` (KPI, its Celery workers, Enketo,
  Kobo's nginx). `kobo/docker-compose.frontend.iita.yml` is applied last: no published ports,
  and the front end joins the platform network, where the gateway routes the three hostnames to
  Kobo's nginx (alias `kobo-nginx`) and resolves them, and `auth.`, for the containers.
- **Sign-in** — `kobo/iita_kpi` is mounted into the stock KPI image and enabled with
  `DJANGO_SETTINGS_MODULE=iita_kpi.settings` (KPI's production settings plus):
  - Keycloak as an OpenID Connect app (realm client `kobo-kpi`, secret `KC_KOBO_CLIENT_SECRET`);
    the gateway sends KPI's `/accounts/login/` to it, so signing in to the platform signs in to KPI;
  - the first sign-in creates the KPI user (no sign-up form, no KPI password; an existing KPI
    user with the same email is linked). The username comes from the email (KPI's rules, and
    never one of KPI's own routes, e.g. `admin@…` becomes `admin_2`);
  - the platform decides who gets in and what they see (`PUT /iita-api/users/`, pushed by the API's
    `KoboAccessSync` when a user's account changes and every `app.kobo.access-sync-interval`, 2 minutes; changed access only, plus everyone again every `app.kobo.access-resync-interval`, 10 minutes, so new library items and forms reach users):
    permission `formbuilder:access` (default: SUPER_ADMIN, ADMIN, DATA_MANAGER, MEL_STAFF; grant or
    revoke it per user) creates/activates the user's KPI account, else deactivates it; with
    `formbuilder:all-forms` (same defaults and per-user switch) they are a KPI superuser and see every
    form, otherwise they get exactly the forms linked to the projects in their platform data scope
    (program / project / tenant) and lose the other linked ones. Forms not linked to any project keep KPI's
    own sharing. The shared library: every active user gets view access to the library items (blocks,
    questions, templates, collections) owned by the KPI users in `KOBO_LIBRARY_OWNERS` (default
    `super_admin`; curators create or move shared items under those accounts), so they can reuse
    them in their forms, where the copy is editable, without being able to change the original;
  - self-registration is closed; signing out of KPI ends the Keycloak session (Keycloak asks to confirm).
  - Break-glass: `formbuilder.<BASE_DOMAIN>/accounts/login/?local=1` with `super_admin` (password:
    `super_user_password` in `kobo-env/.iita-run.json`).

## Forms in the platform, and data collectors

The platform owns the data-collection experience over KPI's API; KPI stays the form builder.

- **Private API** (`kobo/iita_kpi/api.py`, at `/iita-api/` on KPI, service token
  `KOBO_SERVICE_TOKEN` shared with the platform API): the survey forms a user (by email) can edit,
  a form's structure (groups → questions → choices, from its deployed version), and KPI's data
  collectors (which have no REST API of their own).
- **Linking** — a form's creator links it to a project from the project's page (M&E Framework →
  Projects → Forms); a project can have several. The project's indicators are then mapped
  step by step: form → section (block) → value question → disaggregations / admin areas / filters,
  picked from the form's real questions and choices.
- **Data collectors** — KPI accepts only Basic/Digest auth, API tokens and data-collector tokens
  for submissions (not the SSO session), so each person assigned to collect with a form gets a
  KPI data collector of their own (one collector group per form). Their personal links
  (Enketo, embedded in the platform at `/forms/<id>` or opened directly; KoboCollect server URL)
  carry its token, and KPI's project history records each submission with the collector's name
  (`Name <email> · <platform user id>`). Assignees need `forms:collect` (the Enumerator role).
  The platform pushes assignments to KPI through its provisioning queue (KOBO target), revokes
  links on unassignment or deactivation, and can rotate a link.
- **Forms page** (`app.<BASE_DOMAIN>/forms`, "Forms" in the launcher): per project, the forms of
  the projects a user can access (`forms:view`) and the forms they collect with, with their links.

## Look and feel

KPI and Enketo wear the platform's theme (`frontend/src/lib/theme/theme.ts`): navy, the orange
primary, Public Sans, 8px corners, the Amilen logo and the platform's favicon (`kobo/theme/assets`;
the gateway also serves the favicon for Enketo and as `/favicon.ico`).

- **KPI (FormBuilder)**: the image `iita-me/kpi:2.026.37-iita` (`KPI_IMAGE`) is the stock KPI
  image with `kobo/theme/kpi/apply_theme.py` applied to its sources and its frontend recompiled
  with KPI's own webpack build. The script re-colours KPI's Sass palette (`jsapp/scss/colors.scss`:
  grays → the app's navy-tinted neutrals, blue → orange, teal → the app's green) and Mantine theme,
  swaps Roboto for Public Sans, the header logo and the favicon. Each edit checks its anchor, so a
  KPI upgrade that moved one fails the build instead of shipping half a theme.
  `./kobo/kobo.sh build-theme` rebuilds it (`up` builds it when missing); for production, build it
  once and push it to your registry, then set `KPI_IMAGE` to that tag.
- **Enketo (web forms)**: the logo (linking to the app) and the hidden "Powered by" footer are
  Enketo settings, written into `kobo-env/enketo_express/config.json` by `generate-env.py`
  (`generate`, then `restart enketo_express`). The gateway's `ee.` block swaps Enketo's brand
  colours and font in its stylesheets (`sub_filter`) and links `kobo/theme/web/enketo.css`
  (font files, page, header, buttons, focus rings), served at `ee.<domain>/__iita/`.

## Upgrading

Bump `KOBO_VERSION` in `generate-env.py` and the `me_data` submodule (your fork synced to the
upstream tag) together, run `./kobo/kobo.sh generate`, `pull`, `up`; KPI runs its migrations on
start. Read KoboToolbox's release notes first. Bump the KPI version in `kobo/theme/kpi/Dockerfile`
and `KPI_IMAGE`, run `build-theme` and fix any anchor `apply_theme.py` reports; check Enketo's
colours in the gateway still match its `theme-kobo.css`.
