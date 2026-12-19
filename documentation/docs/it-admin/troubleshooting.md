# Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Redirect loop on `app.` / `auth.` after sign-in; links or cookies use `http://` | the proxy headers are missing: the host nginx must send `X-Forwarded-Proto https`. Test: `curl -sI -H 'X-Forwarded-Proto: https' http://127.0.0.1:8081/ -H 'Host: app.<domain>'` |
| Keycloak: "HTTPS required" | `KC_SSL_REQUIRED=all` with a request that arrived without `X-Forwarded-Proto https` |
| `OIDC issuer mismatch`, `ECONNREFUSED …:443`, `fetch failed` in the frontend logs | containers cannot reach the public hostname: is the production overlay active (`docker inspect me-ui \| grep -A6 ExtraHosts`)? Firewall rule for Docker's range? nginx on all interfaces? |
| API 401 for every call, `Invalid issuer` | the issuer must equal `https://auth.<domain>/realms/iita` exactly; it comes from `PUBLIC_SCHEME` and `BASE_DOMAIN` in `.env` |
| `502` right after login | response header size: raise `proxy_buffer_size` in the host nginx |
| `502 Bad Gateway` on a subdomain | the gateway or the app is down or starting: `docker compose ps`; `curl -sI http://127.0.0.1:8081` |
| `host not found in upstream kobo-nginx`, Kobo hosts give 502 | Kobo is not up (`./kobo/kobo.sh up`) or the network name differs: `docker network ls`, keep `COMPOSE_PROJECT_NAME` pinned |
| Kobo redirect-loops between http and https, or CSRF "Origin checking failed" | Kobo must see `X-Forwarded-Proto https`; re-run `./kobo/kobo.sh generate` **after** setting `PUBLIC_SCHEME=https`, then `up` |
| Enketo cannot load a form | Enketo reaches `kc.` / `formbuilder.` via the host nginx: same checks as the issuer row; `docker exec kobofe-enketo_express-1 getent hosts kc.<domain>` should show the Docker host |
| Keycloak restarting with a hostname error | `BASE_DOMAIN` / `PUBLIC_SCHEME` unset: `docker compose config \| grep KC_HOSTNAME` |
| Emails not arriving | API emails use SMTP in `backend/.env`; invitations and password resets use the realm's **Email** settings in Keycloak |
| Kobo sign-in: "No access to data collection" | the user lacks `formbuilder:access`, or the API has not synced them yet (up to 2 minutes) |
| Pipeline dump: "KOBO_TOKEN is not set", or a bare 404 on a form's `data.json` | the pipeline has no (or a stale) Kobo API token, or its user cannot see the form: set `KOBO_TOKEN` in `kobo_pipeline/.env` and `docker compose up -d --force-recreate kobo_pipeline` |
| Library load: "did not finish in 2 minutes" | Kobo's background worker (Celery) is not running |
| Keycloak sign-in 500, `Failed to find LOGIN theme enterprise-theme` | stale theme mount after a `git pull`: `docker compose up -d --force-recreate keycloak` |
| A user cannot see data they should | check their role, organisation, scope and privacy flags ([Users](../dashboard-admin/iam/users.md)) |
| Dashboards empty after data collection | pipeline not run, or the indicator's form/block mapping is wrong: [Data logs](../dashboard-admin/framework/outcomes.md) and [Pipeline](../data-collection/pipeline.md) |
| Config change has no effect | `docker compose up -d`; `docker compose config` shows the merged result |

Escalate with: `docker compose ps`, the last 200 log lines of the failing service, the time, and what the user did.
