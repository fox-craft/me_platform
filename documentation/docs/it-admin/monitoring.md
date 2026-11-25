# Monitoring

The platform ships **no monitoring agent**: use the checks below by hand, from a script, or from your uptime tool.

## Is it up?

| Check | Healthy |
|---|---|
| `docker compose ps` and `./kobo/kobo.sh ps` | every service `running` (the database `healthy`) |
| `curl -sI https://app.<domain>/` | `307` to `/login` |
| `curl -s https://app.<domain>/meapi/actuator/health` | `{"status":"UP"}` expected (the API's public health endpoint; confirm once on your deployment) |
| `curl -sI https://auth.<domain>/realms/iita/.well-known/openid-configuration` | `200`, and the `issuer` is `https://auth.<domain>/realms/iita` |
| `curl -sI https://formbuilder.<domain>/` | `200` or a redirect to sign-in |
| `curl -sI https://kc.<domain>/formList` | `401` with an OpenRosa body (the endpoint is alive; it wants a token) |
| `curl -sI https://app.<domain>/guides/` | `200` (documentation) |

Point an external uptime monitor at the app, `auth.`, `formbuilder.`, `kc.` URLs and `app.<domain>/guides/`, and alert on a
non-2xx/3xx answer or on the Keycloak `issuer` changing.

## Logs

```sh
docker compose logs -f --tail=200 meapi frontend keycloak nginx
./kobo/kobo.sh logs kpi             # also: enketo_express, nginx, worker
sudo tail -f /var/log/nginx/error.log
```

## What to watch

| Signal | Where | Meaning |
|---|---|---|
| **Provisioning backlog** | the Users page set-up status, or `GET /users/provisioning-status` | accounts waiting for Keycloak or KoboToolbox; failed tasks show the reason and a **retry** |
| **Email outbox** | table `app_email_outbox`, rows `FAILED` | an email could not be sent after its retries (the body is cleared once sent or failed); check SMTP |
| **Nightly pipeline** | `docker compose logs ofelia`; **Admin → Data → Data logs** | exit code 1 if any project, indicator or load failed; "last synced" should be today |
| **Disk** | `df -h`; `docker system df` | the database, Kobo's volumes and media grow |
| **Memory** | `docker stats` | Kobo needs 8 GB on its own |
| **Certificates** | `sudo certbot certificates` | renewal timer reloads nginx |
| **Sign-in errors** | Keycloak logs; the app's `/auth/error` page | token or issuer problems |

## Scheduled pipeline

Ofelia runs `/app/kobo_pipeline/run_pipeline.sh` in `kobo_pipeline_base` at **02:00 UTC** (`no-overlap`). Inspect with
`docker compose logs ofelia`. Run it now:

```sh
docker exec kobo_pipeline_base /app/kobo_pipeline/run_pipeline.sh
```

## Health of the integrations

- **Keycloak ↔ API:** a stuck invitation or role change almost always means the API cannot reach Keycloak; look at the
  user's set-up status and the `meapi` logs.
- **API ↔ KoboToolbox:** collector links and FormBuilder access need `KOBO_SERVICE_TOKEN` to match on both sides and
  `KOBO_URL` to be reachable from the API container. Access is re-synced every 2 minutes (changed users) and 10 minutes
  (everyone).
