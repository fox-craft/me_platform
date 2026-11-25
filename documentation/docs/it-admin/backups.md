# Backups and restore

## What holds state

| State | Where | Back up with |
|---|---|---|
| Platform data **and** Keycloak (users, realm) | `medb`, volume `./volumes/pg_data` | `docker exec medb pg_dumpall -U monitoring \| gzip > backup-$(date +%F).sql.gz` |
| Kobo forms and submissions | `kobobe` Postgres and Mongo volumes, KPI media | `./kobo/kobo.sh be exec postgres pg_dumpall -U kobo`, `./kobo/kobo.sh be exec mongo mongodump --archive`; or snapshot the volumes |
| Kobo secrets and config | `kobo-env/` (especially `.iita-run.json`) | copy to a secrets store: **losing it means losing Kobo's keys** |
| Configuration | `.env`, `backend/.env`, `frontend/.env`, `kobo_pipeline/.env` | copy to a secrets store |
| Certificates | `/etc/letsencrypt` | optional (re-issuable) |
| Documentation | the repository | git |

## Policy

- Keep at least **7 daily and 4 weekly** copies, **off the server**.
- **Test a restore** on a scratch host once: restore the SQL into a fresh `medb`, start the stack, sign in.
- Back up *before* every update and before changing the Keycloak realm.

## Restore the platform database

```sh
docker compose stop meapi frontend keycloak
gunzip -c backup-YYYY-MM-DD.sql.gz | docker exec -i medb psql -U monitoring postgres
docker compose up -d
```

(Adapt the user to your `POSTGRES_USER`. A `pg_dumpall` restore into a fresh database is simplest.)

## What can be rebuilt

- The **documentation**, gateway and theme images are rebuilt from the repository.
- **Outcomes** can be recomputed from the Kobo submissions by the pipeline, but reviewed (verified/flagged) states and
  manual values cannot: back up the database.
