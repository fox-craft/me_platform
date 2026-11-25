# Secrets and credentials

## Where each lives

| Secret | File | Notes |
|---|---|---|
| Keycloak admin and database passwords, client secrets (`me-web`, `meapi-admin`, `kobo-kpi`), `KOBO_SERVICE_TOKEN` | `.env` | shared by Keycloak, the API and the frontend, so each is set once |
| Database password, SMTP, first super admin, access-request mailboxes | `backend/.env` | |
| Frontend `AUTH_SECRET`, GeoNames username | `frontend/.env` | |
| Pipeline database DSN, Kobo API key | `kobo_pipeline/.env` | `KOBO_TOKEN` is a dedicated service user's API key |
| Kobo database passwords, keys, break-glass `super_admin` password | `kobo-env/.iita-run.json` | kept across re-runs of `generate` |
| Institution SSO client secret | `keycloak/sso/<institution>.env` | gitignored |
| Library-loading tokens | `kobo_upload_lib/.env` | gitignored |

All are gitignored. `chmod 600` them (`chmod -R go-rwx kobo-env`). Never commit or paste them into chat or tickets.

## Rotate a secret

Change it in `.env`, then `docker compose up -d`. Client secrets must **also** be changed in Keycloak
(Clients → the client → Credentials) or the realm recreated. `KOBO_SERVICE_TOKEN` and `KC_KOBO_CLIENT_SECRET` also
need `./kobo/kobo.sh up`, because KPI reads them.

## Day-one credentials

- Replace the bootstrap credentials: create a named Keycloak admin with 2FA and delete the temporary one.
- Change the platform super admin's password in the account console.
- The break-glass KPI login (`/accounts/login/?local=1`, user `super_admin`) uses the password in `.iita-run.json`:
  store it where only IT can reach it.

## Entra client secret

Expires (commonly within 24 months): create a new one before the old expires, put it in the SSO env file and
re-run `configure_sso.py apply`. Put the date in a calendar. See [Single sign-on](sso.md).
